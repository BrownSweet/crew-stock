from fastapi.testclient import TestClient

from zhangzui.core.security import REQUEST_HEADER, REQUEST_HEADER_VALUE


def test_csrf_header_and_setup_login_and_invites(app, client):
    # Missing header must be blocked for mutations.
    raw_client = TestClient(app, base_url="http://localhost")
    blocked = raw_client.post("/api/v1/auth/setup", json={})
    assert blocked.status_code == 403

    status0 = client.get("/api/v1/auth/status").json()
    assert status0["configured"] is False
    assert status0["authenticated"] is False

    # Wrong bootstrap token rejected.
    bad = client.post(
        "/api/v1/auth/setup",
        json={"username": "boss", "password": "admin-password-123", "bootstrap_token": "wrong"},
    )
    assert bad.status_code == 403

    # Valid admin setup.
    ok = client.post(
        "/api/v1/auth/setup",
        json={
            "username": "boss",
            "password": "admin-password-123",
            "bootstrap_token": "zhangzui-test-bootstrap-token-0123456789",
        },
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["role"] == "admin"

    # Second setup must fail.
    dup = client.post(
        "/api/v1/auth/setup",
        json={
            "username": "boss2",
            "password": "admin-password-123",
            "bootstrap_token": "zhangzui-test-bootstrap-token-0123456789",
        },
    )
    assert dup.status_code == 409

    # Create viewer invite code.
    inv_resp = client.post(
        "/api/v1/auth/invites",
        json={"role": "viewer", "max_uses": 1, "expires_in_hours": 24, "note": "种子好友"},
    )
    assert inv_resp.status_code == 201
    code = inv_resp.json()["code"]
    assert code.startswith("ZZ-")

    # Register viewer in a fresh session.
    viewer = TestClient(app, base_url="http://localhost")
    viewer.headers[REQUEST_HEADER] = REQUEST_HEADER_VALUE
    reg = viewer.post(
        "/api/v1/auth/register",
        json={"username": "friend1", "password": "viewer-password-123", "invite_code": code},
    )
    assert reg.status_code == 201
    assert reg.json()["user"]["role"] == "viewer"

    # Invite max_uses=1 exhausted.
    reg2 = viewer.post(
        "/api/v1/auth/register",
        json={"username": "friend2", "password": "viewer-password-123", "invite_code": code},
    )
    assert reg2.status_code == 403

    # Viewer can read runs/workflows but cannot access admin models/usage or create runs.
    assert viewer.get("/api/v1/workflows").status_code == 200
    assert viewer.get("/api/v1/runs").status_code == 200
    assert viewer.get("/api/v1/models").status_code == 403
    assert viewer.get("/api/v1/usage").status_code == 403
    assert viewer.post("/api/v1/runs", json={"title": "x", "text": "hello"}).status_code == 403

    # Admin disables viewer; viewer session is revoked.
    users = client.get("/api/v1/auth/users").json()
    friend = next(u for u in users if u["username"] == "friend1")
    patch = client.patch(f"/api/v1/auth/users/{friend['id']}", json={"is_active": False, "plan_tier": "pro"})
    assert patch.status_code == 200
    assert patch.json()["plan_tier"] == "pro"
    assert viewer.get("/api/v1/runs").status_code == 401
