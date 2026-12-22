"""独立定时采集与巡检引擎（Collector）：支持可插拔数据源、静默断流告警与租约保护。"""

from __future__ import annotations

import logging
import signal
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any, Literal

from sqlalchemy import select, text

from zhangzui.ai.worker import heartbeat
from zhangzui.core.config import get_settings
from zhangzui.core.errors import AppError
from zhangzui.db.base import now
from zhangzui.db.session import make_engine, make_sessions
from zhangzui.modules.collector.models import CollectorJob

logger = logging.getLogger(__name__)


@dataclass
class CollectorContext:
    job_id: str
    collector_type: str
    config: dict[str, Any]
    settings: Any
    sessions: Any
    workflow_registry: Any


@dataclass
class CollectorOutcome:
    status: Literal["ok", "warning"] = "ok"
    message: str = "采集正常"
    created_run_ids: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CollectorSpec:
    type: str
    name: str
    description: str
    default_interval_seconds: int
    handler: Callable[[CollectorContext], CollectorOutcome]


class CollectorRegistry(dict[str, CollectorSpec]):
    def register(self, spec: CollectorSpec) -> None:
        if spec.type in self:
            raise ValueError(f"重复注册采集器：{spec.type}")
        self[spec.type] = spec

    def require(self, collector_type: str) -> CollectorSpec:
        if collector_type not in self:
            raise AppError("unknown_collector", "未知采集器类型", 404)
        return self[collector_type]

    def catalog(self) -> list[dict[str, Any]]:
        return [
            {
                "type": item.type,
                "name": item.name,
                "description": item.description,
                "default_interval_seconds": item.default_interval_seconds,
            }
            for item in self.values()
        ]


def run_job_once(
    settings,
    sessions,
    workflow_registry,
    collector_registry: CollectorRegistry,
    job_id: str,
) -> dict[str, Any]:
    with sessions.begin() as db:
        job = db.get(CollectorJob, job_id)
        if not job:
            raise AppError("not_found", "采集任务不存在", 404)
        spec = collector_registry.require(job.collector_type)
        config = dict(job.config_json or {})
        interval = max(10, int(job.interval_seconds or spec.default_interval_seconds))
        job.last_status = "running"
        job.updated_at = now()

    ctx = CollectorContext(
        job_id=job_id,
        collector_type=spec.type,
        config=config,
        settings=settings,
        sessions=sessions,
        workflow_registry=workflow_registry,
    )

    try:
        outcome = spec.handler(ctx)
        if not isinstance(outcome, CollectorOutcome):
            raise AppError("invalid_collector_outcome", "采集器返回值不符合契约")
        finished = now()
        with sessions.begin() as db:
            job = db.get(CollectorJob, job_id)
            if not job:
                return {}
            job.last_run_at = finished
            job.next_run_at = finished + interval
            job.last_status = outcome.status
            job.last_message = outcome.message[:500]
            if outcome.status == "warning":
                job.consecutive_failures += 1
                job.alert_active = True
            else:
                job.consecutive_failures = 0
                job.alert_active = False
            job.updated_at = finished
            return {
                "job_id": job.id,
                "status": job.last_status,
                "message": job.last_message,
                "alert_active": job.alert_active,
                "created_run_ids": outcome.created_run_ids,
                "metrics": outcome.metrics,
            }
    except Exception as exc:
        finished = now()
        error_msg = exc.message if isinstance(exc, AppError) else f"{type(exc).__name__}: {exc}"
        with sessions.begin() as db:
            job = db.get(CollectorJob, job_id)
            if job:
                job.last_run_at = finished
                job.consecutive_failures += 1
                # Exponential backoff capped at 4x interval while keeping alert visibility.
                backoff = min(interval * (2 ** min(job.consecutive_failures - 1, 2)), max(interval * 4, 3600))
                job.next_run_at = finished + backoff
                job.last_status = "error"
                job.last_message = error_msg[:500]
                job.alert_active = job.consecutive_failures >= 2
                job.updated_at = finished
        logger.warning("collector_job_failed id=%s type=%s err=%s", job_id, spec.type, type(exc).__name__)
        return {
            "job_id": job_id,
            "status": "error",
            "message": error_msg[:500],
            "alert_active": True,
            "created_run_ids": [],
            "metrics": {},
        }


def run_due_jobs(settings, sessions, workflow_registry, collector_registry: CollectorRegistry) -> int:
    current = now()
    with sessions() as db:
        due_ids = list(
            db.scalars(
                select(CollectorJob.id)
                .where(
                    CollectorJob.enabled.is_(True),
                    (CollectorJob.next_run_at.is_(None)) | (CollectorJob.next_run_at <= current),
                )
                .order_by(CollectorJob.next_run_at)
                .limit(20)
            )
        )
    for job_id in due_ids:
        heartbeat(sessions, "collector", active_task_id=job_id, status="running")
        run_job_once(settings, sessions, workflow_registry, collector_registry, job_id)
    heartbeat(sessions, "collector", active_task_id=None, status="idle")
    return len(due_ids)


def run_collector_forever() -> None:
    from zhangzui.bootstrap import build_collector_registry, build_registry

    settings = get_settings()
    lock_name = "zhangzui-collector-" + sha256(settings.mysql_database.encode()).hexdigest()[:28]
    engine = make_engine(settings)
    sessions = make_sessions(engine)
    workflow_registry = build_registry()
    collector_registry = build_collector_registry()
    stop_event = threading.Event()

    def handle_stop(signum, frame):
        stop_event.set()

    signal.signal(signal.SIGTERM, handle_stop)
    signal.signal(signal.SIGINT, handle_stop)

    with engine.connect() as guard:
        if guard.scalar(text("SELECT GET_LOCK(:name, 0)"), {"name": lock_name}) != 1:
            raise RuntimeError("同一数据库已有 Collector 进程正在运行")
        try:
            heartbeat(sessions, "collector", status="idle")
            while not stop_event.is_set():
                if (
                    guard.scalar(text("SELECT IS_USED_LOCK(:name) = CONNECTION_ID()"), {"name": lock_name})
                    != 1
                ):
                    raise RuntimeError("Collector 数据库租约已丢失")
                run_due_jobs(settings, sessions, workflow_registry, collector_registry)
                stop_event.wait(settings.collector_poll_seconds)
        finally:
            guard.scalar(text("SELECT RELEASE_LOCK(:name)"), {"name": lock_name})
            engine.dispose()
