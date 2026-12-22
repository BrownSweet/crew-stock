import os
import socket
from pathlib import Path

os.environ["CREWAI_STORAGE_DIR"] = str(Path(__file__).parent / ".crewai-test-storage")

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from zhangzui.api.app import create_app
from zhangzui.core.config import Settings
from zhangzui.core.security import REQUEST_HEADER, REQUEST_HEADER_VALUE
from zhangzui.db import models  # noqa: F401
from zhangzui.db.base import Base


@pytest.fixture(autouse=True)
def no_external_network(monkeypatch):
    original = socket.socket.connect

    def connect(sock, address):
        if isinstance(address, tuple) and address[0] not in {"127.0.0.1", "::1", "localhost"}:
            raise RuntimeError("离线测试禁止访问外部网络")
        return original(sock, address)

    monkeypatch.setattr(socket.socket, "connect", connect)


@pytest.fixture()
def settings(tmp_path):
    return Settings(
        _env_file=None,
        app_secret_key=Fernet.generate_key().decode(),
        bootstrap_token="zhangzui-test-bootstrap-token-0123456789",
        upload_dir=tmp_path / "uploads",
        data_dir=tmp_path / "data",
        max_input_chars=20000,
    )


@pytest.fixture()
def app(settings):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    application = create_app(settings, engine)
    yield application
    engine.dispose()


@pytest.fixture()
def client(app):
    with TestClient(app, base_url="http://localhost") as c:
        c.headers[REQUEST_HEADER] = REQUEST_HEADER_VALUE
        yield c


@pytest.fixture()
def admin(client):
    resp = client.post(
        "/api/v1/auth/setup",
        json={
            "username": "boss",
            "password": "admin-password-123",
            "bootstrap_token": "zhangzui-test-bootstrap-token-0123456789",
        },
    )
    assert resp.status_code == 200, resp.text
    return client


@pytest.fixture()
def configured(admin):
    fast = admin.post(
        "/api/v1/models",
        json={
            "name": "测试快筛模型",
            "base_url": "http://127.0.0.1:39090/v1",
            "model": "deepseek-chat",
            "api_key": "synthetic-fast-key",
            "timeout_seconds": 15,
            "default_max_tokens": 4096,
            "supports_vision": True,
            "disable_thinking": True,
            "input_price": 0.2,
            "output_price": 0.6,
        },
    )
    assert fast.status_code == 201, fast.text
    fast_profile = fast.json()

    deep = admin.post(
        "/api/v1/models",
        json={
            "name": "测试深研模型",
            "base_url": "http://127.0.0.1:39090/v1",
            "model": "deepseek-reasoner",
            "api_key": "synthetic-deep-key",
            "timeout_seconds": 60,
            "default_max_tokens": 16000,
            "supports_vision": False,
            "disable_thinking": True,
            "input_price": 0.5,
            "output_price": 2.0,
        },
    )
    assert deep.status_code == 201, deep.text
    deep_profile = deep.json()

    assert (
        admin.put("/api/v1/models/bindings/fast_signal", json={"profile_id": fast_profile["id"]}).status_code
        == 200
    )
    assert (
        admin.put("/api/v1/models/bindings/vision_parse", json={"profile_id": fast_profile["id"]}).status_code
        == 200
    )
    assert (
        admin.put("/api/v1/models/bindings/deep_research", json={"profile_id": deep_profile["id"]}).status_code
        == 200
    )
    return admin, fast_profile, deep_profile
