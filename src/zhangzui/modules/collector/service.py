from typing import Any

from pydantic import BaseModel, Field

from zhangzui.core.errors import AppError
from zhangzui.db.base import now
from zhangzui.modules.collector.models import CollectorJob


class CollectorJobInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    collector_type: str = Field(min_length=1, max_length=64)
    enabled: bool = False
    interval_seconds: int = Field(default=300, ge=15, le=86400)
    config_json: dict[str, Any] = Field(default_factory=dict)


def public_job(row: CollectorJob) -> dict:
    return {
        "id": row.id,
        "name": row.name,
        "collector_type": row.collector_type,
        "enabled": row.enabled,
        "interval_seconds": row.interval_seconds,
        "config_json": row.config_json or {},
        "next_run_at": row.next_run_at,
        "last_run_at": row.last_run_at,
        "last_status": row.last_status,
        "last_message": row.last_message,
        "consecutive_failures": row.consecutive_failures,
        "alert_active": row.alert_active,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }


def save_job(db, collector_registry, body: CollectorJobInput, row: CollectorJob | None = None) -> dict:
    collector_registry.require(body.collector_type)
    stamp = now()
    if row is None:
        row = CollectorJob(
            name=body.name.strip(),
            collector_type=body.collector_type,
            enabled=body.enabled,
            interval_seconds=body.interval_seconds,
            config_json=body.config_json,
            next_run_at=stamp if body.enabled else None,
            created_at=stamp,
            updated_at=stamp,
        )
        db.add(row)
    else:
        was_enabled = row.enabled
        row.name = body.name.strip()
        row.collector_type = body.collector_type
        row.enabled = body.enabled
        row.interval_seconds = body.interval_seconds
        row.config_json = body.config_json
        if body.enabled and not was_enabled:
            row.next_run_at = stamp
        elif not body.enabled:
            row.next_run_at = None
        row.updated_at = stamp
    db.commit()
    return public_job(row)


def toggle_job(db, job_id: str, enabled: bool) -> dict:
    row = db.get(CollectorJob, job_id)
    if not row:
        raise AppError("not_found", "采集任务不存在", 404)
    stamp = now()
    row.enabled = enabled
    row.next_run_at = stamp if enabled else None
    row.updated_at = stamp
    db.commit()
    return public_job(row)
