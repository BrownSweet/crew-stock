from collections import defaultdict, deque
from contextlib import asynccontextmanager
from threading import Lock
from time import monotonic

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from zhangzui import __version__
from zhangzui.api.deps import require_admin
from zhangzui.bootstrap import build_collector_registry, build_registry
from zhangzui.core.config import get_settings
from zhangzui.core.errors import AppError
from zhangzui.core.security import REQUEST_HEADER, REQUEST_HEADER_VALUE, password_hash
from zhangzui.db.session import make_engine, make_sessions
from zhangzui.modules.auth.router import router as auth_router
from zhangzui.modules.collector.router import router as collector_router
from zhangzui.modules.files.router import router as files_router
from zhangzui.modules.models.router import router as models_router
from zhangzui.modules.runs.router import router as runs_router
from zhangzui.modules.system.router import router as system_router
from zhangzui.modules.usage.router import router as usage_router


def create_app(settings=None, engine=None, registry=None, collector_registry=None) -> FastAPI:
    settings = settings or get_settings()
    engine = engine or make_engine(settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        engine.dispose()

    app = FastAPI(
        title="张嘴（Zhangzui）API",
        version=__version__,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.sessions = make_sessions(engine)
    app.state.registry = registry if registry is not None else build_registry()
    app.state.collector_registry = (
        collector_registry if collector_registry is not None else build_collector_registry()
    )
    app.state.dummy_password_hash = password_hash.hash("invalid-credential-placeholder")

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.host_list)

    attempts: dict[str, deque[float]] = defaultdict(deque)
    lock = Lock()
    auth_rate_limited_paths = {"/api/v1/auth/login", "/api/v1/auth/setup", "/api/v1/auth/register"}

    @app.middleware("http")
    async def request_boundary(request: Request, call_next):
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            if request.headers.get(REQUEST_HEADER) != REQUEST_HEADER_VALUE:
                return JSONResponse(
                    {"error": {"code": "invalid_request", "message": "缺少合法请求校验头"}},
                    status_code=403,
                )
            if request.url.path in auth_rate_limited_paths:
                client = request.client.host if request.client else "unknown"
                with lock:
                    bucket = attempts[client]
                    stamp = monotonic()
                    while bucket and bucket[0] < stamp - 60:
                        bucket.popleft()
                    if len(bucket) >= 12:
                        return JSONResponse(
                            {"error": {"code": "rate_limited", "message": "尝试过于频繁，请稍后再试"}},
                            status_code=429,
                        )
                    bucket.append(stamp)
                    if len(attempts) > 10000:
                        attempts.clear()

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(AppError)
    async def application_error(request: Request, exc: AppError):
        return JSONResponse({"error": {"code": exc.code, "message": exc.message}}, status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse(
            {
                "error": {
                    "code": "validation_error",
                    "message": "参数不合法，请检查字段格式与长度",
                    "fields": [".".join(map(str, e["loc"])) for e in exc.errors()],
                }
            },
            status_code=422,
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, exc: SQLAlchemyError):
        return JSONResponse(
            {"error": {"code": "database_unavailable", "message": "数据库暂不可用，请检查 MySQL 连接"}},
            status_code=503,
        )

    for router in (
        auth_router,
        system_router,
        models_router,
        files_router,
        runs_router,
        usage_router,
        collector_router,
    ):
        app.include_router(router, prefix="/api/v1")

    @app.get("/api/v1/openapi.json", dependencies=[Depends(require_admin)], include_in_schema=False)
    def schema():
        return get_openapi(title=app.title, version=app.version, routes=app.routes)

    return app
