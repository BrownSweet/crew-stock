"""双通道（fast / deep）任务执行 Worker：fast 低延迟直调 + deep 子进程隔离。"""

from __future__ import annotations

import logging
import multiprocessing
import os
import signal
import threading
import time
from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
from typing import Any, Literal

from sqlalchemy import select, text, update

from zhangzui.ai.registry import WorkflowContext
from zhangzui.core.config import get_settings
from zhangzui.core.errors import AppError
from zhangzui.db.base import now
from zhangzui.db.session import make_engine, make_sessions
from zhangzui.modules.models.models import ModelBinding, ModelProfile
from zhangzui.modules.models.service import read_key, snapshot
from zhangzui.modules.runs.models import Run
from zhangzui.modules.runs.service import add_event
from zhangzui.modules.system.models import WorkerState
from zhangzui.modules.usage.models import Usage

logger = logging.getLogger(__name__)


def recover(sessions, queue: str | None = None) -> int:
    count = 0
    with sessions.begin() as db:
        stmt = select(Run).where(Run.status == "running")
        if queue is not None:
            stmt = stmt.where(Run.queue == queue)
        for row in db.scalars(stmt.with_for_update()):
            row.status = "interrupted"
            row.finished_at = now()
            row.error = "Worker 已重启，任务已中断，请手动重试"
            db.execute(
                update(Usage)
                .where(Usage.run_id == row.id, Usage.status == "pending")
                .values(status="interrupted")
            )
            add_event(db, row.id, "interrupted", row.error)
            count += 1
    return count


def heartbeat(
    sessions,
    name: str,
    active_task_id: str | None = None,
    status: str = "idle",
    detail: str | None = None,
) -> None:
    with sessions.begin() as db:
        db.merge(
            WorkerState(
                name=name,
                heartbeat_at=now(),
                active_task_id=active_task_id,
                status=status,
                detail=detail,
            )
        )


def claim_next(sessions, queue: Literal["fast", "deep"]) -> str | None:
    with sessions.begin() as db:
        row = db.scalar(
            select(Run)
            .where(Run.queue == queue, Run.status == "queued")
            .order_by(Run.created_at)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if not row:
            return None
        row.status = "running"
        row.started_at = now()
        add_event(db, row.id, "running", f"Worker({queue}) 已开始执行")
        return row.id


def fail(sessions, run_id: str, message: str, status: str = "failed") -> None:
    with sessions.begin() as db:
        row = db.get(Run, run_id)
        if row and row.status == "running":
            row.status = status
            row.error = message[:500]
            row.finished_at = now()
            db.execute(
                update(Usage)
                .where(Usage.run_id == row.id, Usage.status == "pending")
                .values(status=status)
            )
            add_event(db, row.id, status, row.error)


def _resolve_purpose_credentials(
    settings,
    sessions,
    purpose: str,
    primary_purpose: str,
    primary_snapshot: dict[str, Any],
    primary_key: str,
) -> tuple[dict[str, Any], str]:
    if purpose == primary_purpose:
        return primary_snapshot, primary_key
    with sessions() as db:
        binding = db.get(ModelBinding, purpose)
        profile = db.get(ModelProfile, binding.profile_id) if binding else None
        if not profile:
            raise AppError("model_not_configured", f"模型用途 {purpose} 尚未绑定模型")
        return snapshot(profile), read_key(db, settings, profile.secret_id)


def execute_one(settings, sessions, registry, run_id: str, llm=None, complete_fn=None) -> None:
    try:
        with sessions() as db:
            row = db.get(Run, run_id)
            if not row:
                return
            workflow = registry.require(row.workflow_id)
            if workflow.version != row.workflow_version:
                raise AppError("version_changed", "工作流版本已变化，请重新创建任务")
            primary_snapshot = dict(row.model_snapshot)
            primary_key = read_key(db, settings, row.secret_id) if llm is None else ""
            payload = dict(row.input_payload or {})
            source_text = str(payload.get("source_text") or payload.get("text") or "")
            queue = row.queue

        def progress(kind: str, message: str) -> None:
            with sessions.begin() as event_db:
                add_event(event_db, run_id, kind, message[:500])

        def do_complete_for(purpose: str, messages, response_model=None, max_tokens: int | None = None):
            if complete_fn is not None:
                return complete_fn(
                    purpose=purpose,
                    messages=messages,
                    response_model=response_model,
                    max_tokens=max_tokens,
                )
            from zhangzui.ai.provider import complete as provider_complete

            snap, key = _resolve_purpose_credentials(
                settings, sessions, purpose, workflow.purpose, primary_snapshot, primary_key
            )
            return provider_complete(
                snap,
                key,
                messages,
                sessions,
                purpose,
                run_id=run_id,
                response_model=response_model,
                max_tokens=max_tokens,
            )

        def do_llm_for(purpose: str):
            if llm is not None and purpose == workflow.purpose:
                return llm
            from zhangzui.ai.provider import make_llm

            snap, key = _resolve_purpose_credentials(
                settings, sessions, purpose, workflow.purpose, primary_snapshot, primary_key
            )
            return make_llm(snap, key, sessions, purpose, run_id=run_id)

        primary_llm = llm if llm is not None else (
            do_llm_for(workflow.purpose) if queue == "deep" else None
        )

        ctx = WorkflowContext(
            run_id=run_id,
            queue=queue,
            payload=payload,
            source_text=source_text,
            settings=settings,
            sessions=sessions,
            llm=primary_llm,
            complete=lambda messages, response_model=None, max_tokens=None: do_complete_for(
                workflow.purpose, messages, response_model=response_model, max_tokens=max_tokens
            ),
            llm_for=do_llm_for,
            complete_for=do_complete_for,
            progress=progress,
        )

        output = workflow.execute(ctx)
        if (
            not isinstance(output, dict)
            or not isinstance(output.get("result"), dict)
            or not isinstance(output.get("markdown"), str)
        ):
            raise AppError("invalid_workflow_output", "工作流输出不符合底座契约")

        with sessions.begin() as db:
            row = db.get(Run, run_id)
            if not row or row.status != "running":
                return
            row.result = output["result"]
            row.markdown = output["markdown"]
            row.status = "succeeded"
            row.finished_at = now()
            add_event(db, row.id, "succeeded", "运行完成")
    except AppError as exc:
        fail(sessions, run_id, exc.message)
    except Exception:
        logger.exception("run_failed id=%s", run_id)
        fail(sessions, run_id, "工作流执行失败，请检查模型配置、输入内容或服务日志")
    logger.info("run_finished id=%s", run_id)


def _deep_child_entry(run_id: str) -> None:
    from zhangzui.bootstrap import build_registry

    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    os.environ["CREWAI_STORAGE_DIR"] = str((settings.data_dir / "crewai").resolve())
    engine = make_engine(settings)
    with open(os.devnull, "w") as sink, redirect_stdout(sink), redirect_stderr(sink):
        execute_one(settings, make_sessions(engine), build_registry(), run_id)
    engine.dispose()


def _run_fast_lane(settings, sessions, registry, stop_event: threading.Event) -> None:
    while not stop_event.is_set():
        try:
            active_id = claim_next(sessions, "fast")
            heartbeat(
                sessions,
                "worker_fast",
                active_task_id=active_id,
                status="running" if active_id else "idle",
            )
            if not active_id:
                stop_event.wait(settings.fast_worker_poll_seconds)
                continue
            execute_one(settings, sessions, registry, active_id)
            heartbeat(sessions, "worker_fast", active_task_id=None, status="idle")
        except Exception:
            logger.exception("fast_lane_loop_error")
            stop_event.wait(min(5.0, settings.fast_worker_poll_seconds * 2))


def run_forever(mode: Literal["all", "fast", "deep"] = "all") -> None:
    from zhangzui.bootstrap import build_registry

    settings = get_settings()
    lock_name = f"zhangzui-worker-{mode}-" + sha256(settings.mysql_database.encode()).hexdigest()[:24]
    engine = make_engine(settings)
    sessions = make_sessions(engine)
    registry = build_registry()
    stop_event = threading.Event()

    def handle_stop(signum, frame):
        stop_event.set()

    signal.signal(signal.SIGTERM, handle_stop)
    signal.signal(signal.SIGINT, handle_stop)

    with engine.connect() as guard:
        if guard.scalar(text("SELECT GET_LOCK(:name, 0)"), {"name": lock_name}) != 1:
            raise RuntimeError(f"同一数据库已有 Worker({mode}) 正在运行")
        recover(sessions, None if mode == "all" else mode)

        fast_thread: threading.Thread | None = None
        if mode in {"all", "fast"}:
            heartbeat(sessions, "worker_fast", status="idle")
            if mode == "fast":
                try:
                    _run_fast_lane(settings, sessions, registry, stop_event)
                finally:
                    guard.scalar(text("SELECT RELEASE_LOCK(:name)"), {"name": lock_name})
                    engine.dispose()
                return
            fast_thread = threading.Thread(
                target=_run_fast_lane,
                args=(settings, sessions, registry, stop_event),
                name="zhangzui-fast-worker",
                daemon=True,
            )
            fast_thread.start()

        try:
            heartbeat(sessions, "worker_deep", status="idle")
            while not stop_event.is_set():
                if (
                    guard.scalar(text("SELECT IS_USED_LOCK(:name) = CONNECTION_ID()"), {"name": lock_name})
                    != 1
                ):
                    raise RuntimeError("Worker 数据库租约已丢失")
                active_id = claim_next(sessions, "deep")
                heartbeat(
                    sessions,
                    "worker_deep",
                    active_task_id=active_id,
                    status="running" if active_id else "idle",
                )
                if not active_id:
                    stop_event.wait(settings.worker_poll_seconds)
                    continue
                with sessions() as db:
                    run_row = db.get(Run, active_id)
                    model_timeout = float((run_row.model_snapshot or {}).get("timeout_seconds") or 120)
                timeout = max(int(model_timeout) + 60, settings.deep_worker_timeout_seconds)
                child = multiprocessing.get_context("spawn").Process(
                    target=_deep_child_entry,
                    args=(active_id,),
                )
                child.start()
                deadline = time.monotonic() + timeout
                while child.is_alive() and not stop_event.is_set() and time.monotonic() < deadline:
                    child.join(timeout=1.0)
                    guard.scalar(text("SELECT 1"))
                    heartbeat(sessions, "worker_deep", active_task_id=active_id, status="running")
                if child.is_alive():
                    child.terminate()
                    child.join(timeout=5.0)
                    if child.is_alive():
                        child.kill()
                        child.join()
                    fail(
                        sessions,
                        active_id,
                        "Worker 停止，任务已中断" if stop_event.is_set() else "运行超过总时限，请手动重试",
                        "interrupted" if stop_event.is_set() else "failed",
                    )
                else:
                    fail(sessions, active_id, "执行进程意外退出，请手动重试")
                heartbeat(sessions, "worker_deep", active_task_id=None, status="idle")
        finally:
            stop_event.set()
            if fast_thread and fast_thread.is_alive():
                fast_thread.join(timeout=5.0)
            guard.scalar(text("SELECT RELEASE_LOCK(:name)"), {"name": lock_name})
            engine.dispose()
