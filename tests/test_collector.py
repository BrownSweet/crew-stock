from zhangzui.ai.collector import CollectorOutcome, CollectorSpec, run_due_jobs


def test_collector_lifecycle_warning_alert_and_recovery(app, admin):
    state = {"mode": "warn"}

    def dummy_handler(ctx):
        if state["mode"] == "warn":
            return CollectorOutcome(status="warning", message="RSSHub 返回空包，疑似 token 失效")
        if state["mode"] == "err":
            raise RuntimeError("连接超时")
        return CollectorOutcome(status="ok", message="拉取到 3 条新推文", metrics={"count": 3})

    app.state.collector_registry.register(
        CollectorSpec(
            type="mock_rsshub",
            name="模拟 X 采集器",
            description="用于单测验证告警与恢复",
            default_interval_seconds=60,
            handler=dummy_handler,
        )
    )

    types = admin.get("/api/v1/collectors/types").json()
    assert any(t["type"] == "system_probe" for t in types)
    assert any(t["type"] == "mock_rsshub" for t in types)

    created = admin.post(
        "/api/v1/collectors/jobs",
        json={
            "name": "黄总 X List 轮询",
            "collector_type": "mock_rsshub",
            "enabled": True,
            "interval_seconds": 60,
            "config_json": {"list_id": "12345"},
        },
    )
    assert created.status_code == 201
    job = created.json()

    # Due job runs and produces silent-failure warning -> alert_active becomes True!
    ran = run_due_jobs(
        app.state.settings,
        app.state.sessions,
        app.state.registry,
        app.state.collector_registry,
    )
    assert ran == 1
    jobs = admin.get("/api/v1/collectors/jobs").json()
    assert jobs[0]["last_status"] == "warning"
    assert jobs[0]["alert_active"] is True
    assert jobs[0]["consecutive_failures"] == 1

    # Recover on manual trigger -> alert clears!
    state["mode"] = "ok"
    trig = admin.post(f"/api/v1/collectors/jobs/{job['id']}/trigger", json={})
    assert trig.status_code == 200
    assert trig.json()["status"] == "ok"
    assert trig.json()["alert_active"] is False

    # Built-in system_probe trigger succeeds offline without rsshub probe.
    probe = admin.post(
        "/api/v1/collectors/jobs",
        json={
            "name": "本地环境自检",
            "collector_type": "system_probe",
            "enabled": False,
            "interval_seconds": 300,
            "config_json": {"check_rsshub": False},
        },
    ).json()
    probe_res = admin.post(f"/api/v1/collectors/jobs/{probe['id']}/trigger", json={})
    assert probe_res.status_code == 200
    assert probe_res.json()["status"] == "ok"
    assert probe_res.json()["metrics"]["skills_loaded"] == 4
