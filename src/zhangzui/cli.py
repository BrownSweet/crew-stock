from getpass import getpass
from pathlib import Path
from typing import Literal

import typer
from alembic.config import Config
from sqlalchemy import delete, select

from alembic import command
from zhangzui.core.config import get_settings
from zhangzui.core.logging import configure_logging

app = typer.Typer(help="张嘴（Zhangzui）平台管理命令")


@app.command()
def api():
    import uvicorn

    settings = get_settings()
    configure_logging()
    uvicorn.run(
        "zhangzui.api.app:create_app",
        factory=True,
        host=settings.api_host,
        port=settings.api_port,
        access_log=False,
        proxy_headers=True,
        forwarded_allow_ips="127.0.0.1",
    )


@app.command()
def worker(queue: Literal["all", "fast", "deep"] = typer.Option("all", help="消费队列模式：all / fast / deep")):
    from zhangzui.ai.worker import run_forever

    configure_logging()
    run_forever(mode=queue)


@app.command()
def collector():
    from zhangzui.ai.collector import run_collector_forever

    configure_logging()
    run_collector_forever()


@app.command("db-upgrade")
def db_upgrade():
    command.upgrade(Config(str(Path.cwd() / "alembic.ini")), "head")


@app.command("reset-password")
def reset_password(username: str = typer.Option("", help="留空默认重置首个管理员密码")):
    from zhangzui.core.security import password_hash
    from zhangzui.db.session import make_engine, make_sessions
    from zhangzui.modules.auth.models import User, UserSession

    first = getpass("新密码（至少 10 字符）：")
    second = getpass("再次输入：")
    if first != second or not 10 <= len(first) <= 128:
        raise typer.BadParameter("两次密码须一致，长度 10–128 字符")
    engine = make_engine(get_settings())
    with make_sessions(engine).begin() as db:
        if username.strip():
            target = db.scalar(select(User).where(User.username == username.strip()))
        else:
            target = db.scalar(select(User).where(User.role == "admin").order_by(User.created_at).limit(1))
        if not target:
            raise typer.BadParameter("目标账号不存在，请先通过网页完成管理员初始化")
        target.password_hash = password_hash.hash(first)
        db.execute(delete(UserSession).where(UserSession.user_id == target.id))
    engine.dispose()
    print(f"账号 {target.username} 密码已重置，所有会话已失效")


@app.command()
def healthcheck():
    import httpx

    from zhangzui.db.base import now
    from zhangzui.db.session import make_engine, make_sessions
    from zhangzui.modules.system.models import WorkerState

    try:
        httpx.get("http://127.0.0.1:8080/healthz", timeout=3, trust_env=False).raise_for_status()
        engine = make_engine(get_settings())
        with make_sessions(engine)() as db:
            current = now()
            deep = db.get(WorkerState, "worker_deep")
            fast = db.get(WorkerState, "worker_fast")
            if not ((deep and current - deep.heartbeat_at <= 20) or (fast and current - fast.heartbeat_at <= 20)):
                raise ValueError("Worker offline")
        engine.dispose()
    except Exception:
        raise typer.Exit(1) from None


if __name__ == "__main__":
    app()
