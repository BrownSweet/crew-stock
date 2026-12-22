from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import delete, select

from zhangzui.ai.purposes import VALID_PURPOSES
from zhangzui.api.deps import get_db, require_admin
from zhangzui.core.errors import AppError
from zhangzui.modules.models.models import ModelBinding, ModelProfile
from zhangzui.modules.models.service import (
    ProfileInput,
    public_profile,
    read_key,
    save_profile,
    snapshot,
)

router = APIRouter(prefix="/models", tags=["模型"], dependencies=[Depends(require_admin)])


@router.get("")
def profiles(db=Depends(get_db)):
    return [
        public_profile(row)
        for row in db.scalars(select(ModelProfile).order_by(ModelProfile.created_at))
    ]


@router.post("", status_code=201)
def create(body: ProfileInput, request: Request, db=Depends(get_db)):
    return save_profile(db, request.app.state.settings, body)


@router.put("/{profile_id}")
def update(profile_id: str, body: ProfileInput, request: Request, db=Depends(get_db)):
    row = db.get(ModelProfile, profile_id)
    if not row:
        raise AppError("not_found", "模型配置不存在", 404)
    return save_profile(db, request.app.state.settings, body, row)


@router.delete("/{profile_id}")
def remove(profile_id: str, db=Depends(get_db)):
    row = db.get(ModelProfile, profile_id)
    if not row:
        raise AppError("not_found", "模型配置不存在", 404)
    db.execute(delete(ModelBinding).where(ModelBinding.profile_id == profile_id))
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.post("/{profile_id}/test")
def test(profile_id: str, request: Request, db=Depends(get_db)):
    from zhangzui.ai.provider import complete

    row = db.get(ModelProfile, profile_id)
    if not row:
        raise AppError("not_found", "模型配置不存在", 404)
    key = read_key(db, request.app.state.settings, row.secret_id)
    complete(
        snapshot(row),
        key,
        [{"role": "user", "content": "Reply with OK."}],
        request.app.state.sessions,
        "connection_test",
        max_tokens=16,
    )
    return {"ok": True, "message": "模型已返回有效响应"}


class BindingInput(BaseModel):
    profile_id: str


@router.get("/bindings/all")
def bindings(db=Depends(get_db)):
    return {row.purpose: row.profile_id for row in db.scalars(select(ModelBinding))}


@router.put("/bindings/{purpose}")
def bind(purpose: str, body: BindingInput, request: Request, db=Depends(get_db)):
    workflow_purposes = {
        p
        for wf in request.app.state.registry.values()
        for p in (wf.purpose, *wf.extra_purposes)
    }
    allowed = VALID_PURPOSES | workflow_purposes
    if purpose not in allowed:
        raise AppError("invalid_purpose", "未知模型能力槽位")
    profile = db.get(ModelProfile, body.profile_id)
    if not profile:
        raise AppError("not_found", "模型配置不存在", 404)
    if purpose == "vision_parse" and not profile.supports_vision:
        raise AppError("vision_required", "视觉解析槽位须绑定支持视觉能力的模型")
    db.merge(ModelBinding(purpose=purpose, profile_id=body.profile_id))
    db.commit()
    return {"ok": True}
