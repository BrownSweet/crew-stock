import json

from crewai import BaseLLM

from zhangzui.ai.worker import claim_next, execute_one, recover
from zhangzui.modules.runs.models import CrewTaskOutput, Run
from zhangzui.workflows.fast_signal import FastSignalDraft


class StubCrewLLM(BaseLLM):
    def __init__(self, reply: str):
        super().__init__(model="stub-deep", temperature=0.0)
        self._reply = reply

    def call(self, messages, **kwargs):
        return self._reply

    def supports_function_calling(self):
        return False

    def supports_stop_words(self):
        return False


def test_dual_queue_isolation_fast_and_deep_crewai_mysql(app, configured):
    admin, _, _ = configured

    # Enqueue one deep run and one fast run.
    deep_resp = admin.post(
        "/api/v1/runs",
        json={
            "workflow_id": "deep_research_brief",
            "title": "NVDA 财报深研",
            "text": "NVIDIA 季度营收增长显著，数据中心需求强劲，但毛利率受新架构爬坡影响略有波动。",
        },
    )
    assert deep_resp.status_code == 202, deep_resp.text
    deep_run = deep_resp.json()
    assert deep_run["queue"] == "deep"

    fast_resp = admin.post(
        "/api/v1/runs",
        json={
            "workflow_id": "fast_signal_extract",
            "title": "黄总推文快筛",
            "text": "NVDA 财报后若回踩 125 美元附近具备观察价值，跌破 118 逻辑失效。",
        },
    )
    assert fast_resp.status_code == 202, fast_resp.text
    fast_run = fast_resp.json()
    assert fast_run["queue"] == "fast"

    # Fast lane claims ONLY fast run; deep run remains queued!
    claimed_fast = claim_next(app.state.sessions, "fast")
    assert claimed_fast == fast_run["id"]
    assert claim_next(app.state.sessions, "fast") is None

    def stub_complete(purpose, messages, response_model=None, max_tokens=None):
        assert purpose == "fast_signal"
        return FastSignalDraft(
            market="US",
            symbol="NVDA.US",
            direction="WATCH",
            horizon="swing",
            headline="NVDA 财报后回踩观察机会",
            tldr_bullets=["回踩 125 附近关注", "跌破 118 逻辑失效"],
            key_levels="观察区 125",
            invalidation="跌破 118",
            counter_risks=["指引波动风险"],
            evidence_quotes=["回踩 125 美元附近具备观察价值"],
            confidence=0.78,
        )

    execute_one(
        app.state.settings,
        app.state.sessions,
        app.state.registry,
        claimed_fast,
        complete_fn=stub_complete,
    )
    fast_detail = admin.get(f"/api/v1/runs/{fast_run['id']}").json()
    assert fast_detail["status"] == "succeeded"
    assert fast_detail["result"]["symbol"] == "NVDA.US"
    assert "NVDA.US" in fast_detail["markdown"]

    # Deep lane claims deep run and executes REAL CrewAI 1.15.30 Flow + MySQLCrew!
    claimed_deep = claim_next(app.state.sessions, "deep")
    assert claimed_deep == deep_run["id"]

    stub_brief = json.dumps(
        {
            "title": "NVIDIA 季度财报证据分层简报",
            "subject": "NVDA.US",
            "stance": "bullish",
            "summary": "数据中心收入增长是核心支撑，需持续跟踪新架构毛利率修复。",
            "claims": [
                {
                    "classification": "fact",
                    "text": "数据中心需求强劲驱动季度营收增长",
                    "source_quote": "NVIDIA 季度营收增长显著，数据中心需求强劲",
                }
            ],
            "counter_evidence": ["新架构爬坡期毛利率略有波动"],
            "gaps": ["缺少完整电话会管理层问答原文"],
            "invalidation_conditions": ["连续两季数据中心增速明显失速或毛利率跌破预期下限"],
        },
        ensure_ascii=False,
    )
    execute_one(
        app.state.settings,
        app.state.sessions,
        app.state.registry,
        claimed_deep,
        llm=StubCrewLLM(stub_brief),
    )

    deep_detail = admin.get(f"/api/v1/runs/{deep_run['id']}").json()
    assert deep_detail["status"] == "succeeded", deep_detail
    assert deep_detail["result"]["subject"] == "NVDA.US"
    assert "逻辑失效条件" in deep_detail["markdown"]

    # Verify MySQLCrew stored task output in crew_task_outputs table.
    with app.state.sessions() as db:
        saved = db.query(CrewTaskOutput).filter_by(run_id=deep_run["id"]).all()
        assert len(saved) >= 1

    # Verify queue filtering and retry preserve snapshot.
    fast_list = admin.get("/api/v1/runs?queue=fast").json()
    assert len(fast_list) == 1 and fast_list[0]["id"] == fast_run["id"]
    retry = admin.post(f"/api/v1/runs/{fast_run['id']}/retry", json={})
    assert retry.status_code == 202
    assert retry.json()["retry_of"] == fast_run["id"]
    assert retry.json()["queue"] == "fast"


def test_recover_marks_orphaned_running_runs_interrupted(app, configured):
    admin, _, _ = configured
    r = admin.post(
        "/api/v1/runs",
        json={"workflow_id": "fast_signal_extract", "title": "中断恢复测试", "text": "BTC 测试"},
    ).json()
    claim_next(app.state.sessions, "fast")
    recovered = recover(app.state.sessions, "fast")
    assert recovered == 1
    with app.state.sessions() as db:
        row = db.get(Run, r["id"])
        assert row.status == "interrupted"
