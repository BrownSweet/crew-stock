from io import BytesIO

from fastapi import APIRouter, Depends, Request, Response, UploadFile
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy import text

from zhangzui import __version__
from zhangzui.ai.purposes import purpose_catalog
from zhangzui.api.deps import get_db, require_admin, require_user
from zhangzui.core.errors import AppError
from zhangzui.db.base import now
from zhangzui.modules.system.models import SystemConfig, WorkerState

router = APIRouter(tags=["系统"])


@router.get("/health")
def health(db=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "ok": True,
        "app": "zhangzui",
        "version": __version__,
        "database": "mysql",
        "crewai": "1.15.30",
    }


@router.get("/system/config")
def config(db=Depends(get_db)):
    row = db.get(SystemConfig, 1)
    return {
        "project_name": row.project_name if row else "张嘴",
        "subtitle": row.subtitle if row else "港美股与加密货币投研及信号引擎",
        "has_icon": bool(row and row.icon),
    }


@router.get("/system/icon")
def icon(db=Depends(get_db)):
    row = db.get(SystemConfig, 1)
    if not row or not row.icon:
        raise AppError("not_found", "未配置图标", 404)
    return Response(content=row.icon, media_type=row.icon_type, headers={"Cache-Control": "no-cache"})


class SystemInput(BaseModel):
    project_name: str = Field(min_length=1, max_length=80, pattern=r".*\S.*")
    subtitle: str = Field(default="港美股与加密货币投研及信号引擎", min_length=1, max_length=160)


@router.put("/system/config", dependencies=[Depends(require_admin)])
def update(body: SystemInput, db=Depends(get_db)):
    row = db.get(SystemConfig, 1) or SystemConfig(id=1)
    row.project_name = body.project_name.strip()
    row.subtitle = body.subtitle.strip()
    db.add(row)
    db.commit()
    return config(db)


@router.put("/system/icon", dependencies=[Depends(require_admin)])
async def upload_icon(file: UploadFile, db=Depends(get_db)):
    content = await file.read(1024 * 1024 + 1)
    await file.close()
    if len(content) > 1024 * 1024:
        raise AppError("icon_too_large", "图标最大 1 MB", 413)
    try:
        with Image.open(BytesIO(content)) as image:
            if image.width * image.height > 4_000_000:
                raise ValueError("large")
            image.thumbnail((256, 256))
            output = BytesIO()
            image.convert("RGBA").save(output, format="PNG")
    except Exception:
        raise AppError("invalid_icon", "请选择有效的 PNG、JPEG、WebP 或 ICO 图片") from None
    row = db.get(SystemConfig, 1) or SystemConfig(id=1)
    row.icon = output.getvalue()
    row.icon_type = "image/png"
    db.add(row)
    db.commit()
    return {"ok": True}


@router.get("/system/workers", dependencies=[Depends(require_user)])
def workers_status(db=Depends(get_db)):
    current = now()
    lanes = {}
    for name, ttl in (("worker_fast", 20.0), ("worker_deep", 20.0), ("collector", 60.0)):
        row = db.get(WorkerState, name)
        alive = bool(row and current - row.heartbeat_at < ttl)
        lanes[name] = {
            "name": name,
            "alive": alive,
            "status": row.status if row and alive else "offline",
            "heartbeat_at": row.heartbeat_at if row else None,
            "active_task_id": row.active_task_id if row and alive else None,
            "detail": row.detail if row else None,
        }
    return {
        "lanes": lanes,
        "worker_alive": lanes["worker_fast"]["alive"] or lanes["worker_deep"]["alive"],
        "collector_alive": lanes["collector"]["alive"],
    }


@router.get("/workflows", dependencies=[Depends(require_user)])
def workflows(request: Request):
    return request.app.state.registry.catalog()


@router.get("/purposes", dependencies=[Depends(require_user)])
def purposes():
    return purpose_catalog()
