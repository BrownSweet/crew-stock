from secrets import compare_digest, token_urlsafe
from typing import Literal

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from zhangzui.api.deps import get_db, require_admin, require_user
from zhangzui.core.errors import AppError
from zhangzui.core.security import COOKIE, new_token, password_hash, token_hash
from zhangzui.db.base import now
from zhangzui.modules.auth.models import InviteCode, User, UserSession

router = APIRouter(prefix="/auth", tags=["认证"])


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=80, pattern=r"^[\w.@-]+$")
    password: str = Field(min_length=10, max_length=128)


class SetupInput(Credentials):
    bootstrap_token: str


class RegisterInput(Credentials):
    invite_code: str = Field(min_length=6, max_length=40)


class PasswordChange(BaseModel):
    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=10, max_length=128)


class InviteCreate(BaseModel):
    role: Literal["member", "viewer"] = "viewer"
    max_uses: int = Field(default=1, ge=1, le=500)
    expires_in_hours: int | None = Field(default=168, ge=1, le=8760)
    note: str = Field(default="", max_length=120)


class UserPatch(BaseModel):
    role: Literal["admin", "member", "viewer"] | None = None
    is_active: bool | None = None
    plan_tier: Literal["free", "pro", "vip"] | None = None


def _public_user(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "is_active": user.is_active,
        "plan_tier": user.plan_tier,
        "plan_expires_at": user.plan_expires_at,
        "created_at": user.created_at,
    }


def _public_invite(invite: InviteCode) -> dict:
    return {
        "code": invite.code,
        "role": invite.role,
        "max_uses": invite.max_uses,
        "used_count": invite.used_count,
        "expires_at": invite.expires_at,
        "revoked": invite.revoked,
        "note": invite.note,
        "created_at": invite.created_at,
    }


def _has_admin(db) -> bool:
    return db.scalar(select(User.id).where(User.role == "admin").limit(1)) is not None


def _issue_session(request: Request, response: Response, db, user: User) -> dict:
    token = new_token()
    settings = request.app.state.settings
    db.add(
        UserSession(
            token_hash=token_hash(token),
            user_id=user.id,
            expires_at=now() + settings.session_hours * 3600,
        )
    )
    db.commit()
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
        max_age=settings.session_hours * 3600,
    )
    return {"authenticated": True, "user": _public_user(user)}


@router.get("/status")
def status(request: Request, db=Depends(get_db)):
    configured = _has_admin(db)
    token = request.cookies.get(COOKIE)
    session = db.get(UserSession, token_hash(token)) if token else None
    user = db.get(User, session.user_id) if (session and session.expires_at > now()) else None
    authenticated = bool(user and user.is_active)
    return {
        "configured": configured,
        "authenticated": authenticated,
        "username": user.username if authenticated else None,
        "role": user.role if authenticated else None,
        "user": _public_user(user) if authenticated else None,
    }


@router.post("/setup")
def setup(body: SetupInput, request: Request, response: Response, db=Depends(get_db)):
    if _has_admin(db):
        raise AppError("already_configured", "管理员已初始化，请直接登录", 409)
    if not compare_digest(
        body.bootstrap_token,
        request.app.state.settings.bootstrap_token.get_secret_value(),
    ):
        raise AppError("invalid_bootstrap", "初始化凭证无效", 403)
    user = User(
        username=body.username,
        password_hash=password_hash.hash(body.password),
        role="admin",
        plan_tier="vip",
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError("already_configured", "管理员已初始化", 409) from None
    return _issue_session(request, response, db, user)


@router.post("/register", status_code=201)
def register(body: RegisterInput, request: Request, response: Response, db=Depends(get_db)):
    if not _has_admin(db):
        raise AppError("not_configured", "系统尚未完成管理员初始化", 400)
    invite = db.scalar(
        select(InviteCode).where(InviteCode.code == body.invite_code.strip()).with_for_update()
    )
    current = now()
    if (
        not invite
        or invite.revoked
        or invite.used_count >= invite.max_uses
        or (invite.expires_at is not None and invite.expires_at < current)
    ):
        raise AppError("invalid_invite", "邀请码无效、已失效或已达使用上限", 403)
    user = User(
        username=body.username,
        password_hash=password_hash.hash(body.password),
        role=invite.role,
        plan_tier="free",
    )
    invite.used_count += 1
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError("username_taken", "该用户名已被使用", 409) from None
    return _issue_session(request, response, db, user)


@router.post("/login")
def login(body: Credentials, request: Request, response: Response, db=Depends(get_db)):
    user = db.scalar(select(User).where(User.username == body.username))
    encoded = user.password_hash if user else request.app.state.dummy_password_hash
    valid = password_hash.verify(body.password, encoded)
    if not user or not valid:
        raise AppError("invalid_credentials", "账号或密码错误", 401)
    if not user.is_active:
        raise AppError("account_disabled", "账号已停用，请联系管理员", 403)
    db.execute(delete(UserSession).where(UserSession.expires_at < now()))
    return _issue_session(request, response, db, user)


@router.post("/logout")
def logout(request: Request, response: Response, db=Depends(get_db)):
    db.execute(delete(UserSession).where(UserSession.token_hash == token_hash(request.cookies.get(COOKIE, ""))))
    db.commit()
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.put("/password")
def change_password(
    body: PasswordChange,
    response: Response,
    user: User = Depends(require_user),
    db=Depends(get_db),
):
    if not password_hash.verify(body.current_password, user.password_hash):
        raise AppError("invalid_password", "当前密码错误", 403)
    user.password_hash = password_hash.hash(body.new_password)
    db.execute(delete(UserSession).where(UserSession.user_id == user.id))
    db.commit()
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/users", dependencies=[Depends(require_admin)])
def list_users(db=Depends(get_db)):
    return [_public_user(row) for row in db.scalars(select(User).order_by(User.created_at))]


@router.patch("/users/{user_id}")
def patch_user(
    user_id: str,
    body: UserPatch,
    admin: User = Depends(require_admin),
    db=Depends(get_db),
):
    target = db.get(User, user_id)
    if not target:
        raise AppError("not_found", "用户不存在", 404)
    if target.id == admin.id and (body.is_active is False or (body.role and body.role != "admin")):
        raise AppError("cannot_lock_self", "不能停用或降级当前登录的管理员账号")
    if body.role is not None:
        target.role = body.role
    if body.is_active is not None:
        target.is_active = body.is_active
        if not body.is_active:
            db.execute(delete(UserSession).where(UserSession.user_id == target.id))
    if body.plan_tier is not None:
        target.plan_tier = body.plan_tier
    db.commit()
    return _public_user(target)


@router.get("/invites", dependencies=[Depends(require_admin)])
def list_invites(db=Depends(get_db)):
    return [
        _public_invite(row)
        for row in db.scalars(select(InviteCode).order_by(InviteCode.created_at.desc()))
    ]


@router.post("/invites", status_code=201)
def create_invite(
    body: InviteCreate,
    admin: User = Depends(require_admin),
    db=Depends(get_db),
):
    code = "ZZ-" + token_urlsafe(8).replace("-", "").replace("_", "")[:10].upper()
    invite = InviteCode(
        code=code,
        role=body.role,
        max_uses=body.max_uses,
        expires_at=now() + body.expires_in_hours * 3600 if body.expires_in_hours else None,
        created_by=admin.id,
        note=body.note.strip(),
    )
    db.add(invite)
    db.commit()
    return _public_invite(invite)


@router.delete("/invites/{code}", dependencies=[Depends(require_admin)])
def revoke_invite(code: str, db=Depends(get_db)):
    invite = db.get(InviteCode, code)
    if not invite:
        raise AppError("not_found", "邀请码不存在", 404)
    invite.revoked = True
    db.commit()
    return {"ok": True}
