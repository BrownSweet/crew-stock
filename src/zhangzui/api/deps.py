from fastapi import Depends, Request

from zhangzui.core.errors import AppError
from zhangzui.core.security import COOKIE, token_hash
from zhangzui.db.base import now
from zhangzui.modules.auth.models import User, UserSession


def get_db(request: Request):
    with request.app.state.sessions() as db:
        yield db


def require_user(request: Request, db=Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE)
    session = db.get(UserSession, token_hash(token)) if token else None
    if not session or session.expires_at < now():
        raise AppError("authentication_required", "请先登录", 401)
    user = db.get(User, session.user_id)
    if not user or not user.is_active:
        raise AppError("account_disabled", "账号已停用，请联系管理员", 403)
    return user


def require_member(user: User = Depends(require_user)) -> User:
    if user.role not in {"admin", "member"}:
        raise AppError("forbidden", "当前账号仅支持只读查看，无法执行此操作", 403)
    return user


def require_admin(user: User = Depends(require_user)) -> User:
    if user.role != "admin":
        raise AppError("admin_required", "此操作仅限管理员执行", 403)
    return user
