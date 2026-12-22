from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import select

from zhangzui.ai.collector import run_job_once
from zhangzui.api.deps import get_db, require_admin, require_user
from zhangzui.core.errors import AppError
from zhangzui.modules.collector.models import CollectorJob
from zhangzui.modules.collector.service import CollectorJobInput, public_job, save_job, toggle_job

router = APIRouter(prefix="/collectors", tags=["采集调度"])


@router.get("/types", dependencies=[Depends(require_user)])
def list_types(request: Request):
    return request.app.state.collector_registry.catalog()


@router.get("/jobs", dependencies=[Depends(require_user)])
def list_jobs(db=Depends(get_db)):
    return [
        public_job(row)
        for row in db.scalars(select(CollectorJob).order_by(CollectorJob.created_at.desc()))
    ]


@router.post("/jobs", status_code=201, dependencies=[Depends(require_admin)])
def create_job(body: CollectorJobInput, request: Request, db=Depends(get_db)):
    return save_job(db, request.app.state.collector_registry, body)


@router.put("/jobs/{job_id}", dependencies=[Depends(require_admin)])
def update_job(job_id: str, body: CollectorJobInput, request: Request, db=Depends(get_db)):
    row = db.get(CollectorJob, job_id)
    if not row:
        raise AppError("not_found", "采集任务不存在", 404)
    return save_job(db, request.app.state.collector_registry, body, row)


class ToggleInput(BaseModel):
    enabled: bool


@router.post("/jobs/{job_id}/toggle", dependencies=[Depends(require_admin)])
def toggle(job_id: str, body: ToggleInput, db=Depends(get_db)):
    return toggle_job(db, job_id, body.enabled)


@router.post("/jobs/{job_id}/trigger", dependencies=[Depends(require_admin)])
def trigger(job_id: str, request: Request):
    return run_job_once(
        request.app.state.settings,
        request.app.state.sessions,
        request.app.state.registry,
        request.app.state.collector_registry,
        job_id,
    )


@router.delete("/jobs/{job_id}", dependencies=[Depends(require_admin)])
def delete_job(job_id: str, db=Depends(get_db)):
    row = db.get(CollectorJob, job_id)
    if not row:
        raise AppError("not_found", "采集任务不存在", 404)
    db.delete(row)
    db.commit()
    return {"ok": True}
