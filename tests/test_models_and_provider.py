import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

from pydantic import BaseModel

from zhangzui.ai.provider import complete
from zhangzui.modules.models.models import Secret


def _start_mock_openai(handler_cls):
    server = HTTPServer(("127.0.0.1", 0), handler_cls)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, f"http://127.0.0.1:{server.server_port}/v1"


class _SampleOut(BaseModel):
    symbol: str
    score: int


def test_encrypted_secret_and_vision_binding_guard(app, configured):
    admin, fast_profile, deep_profile = configured
    # Secret must be encrypted at rest in DB.
    with app.state.sessions() as db:
        secrets = db.query(Secret).all()
        assert len(secrets) == 2
        for sec in secrets:
            assert "synthetic-" not in sec.ciphertext

    # Non-vision model cannot be bound to vision_parse.
    bad = admin.put("/api/v1/models/bindings/vision_parse", json={"profile_id": deep_profile["id"]})
    assert bad.status_code == 400
    assert bad.json()["error"]["code"] == "vision_required"


def test_provider_multimodal_disable_thinking_and_fenced_json_usage(app, configured):
    admin, fast_profile, _ = configured
    captured = {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            captured["body"] = json.loads(self.rfile.read(length).decode())
            payload = {
                "id": "chatcmpl-test",
                "object": "chat.completion",
                "created": 1,
                "model": "deepseek-chat",
                "choices": [
                    {
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            "content": '```json\n{"symbol": "NVDA.US", "score": 92}\n```',
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 1000, "completion_tokens": 500, "total_tokens": 1500},
            }
            raw = json.dumps(payload).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, format, *args):
            pass

    server, base_url = _start_mock_openai(Handler)
    try:
        snap = {**fast_profile, "base_url": base_url}
        result = complete(
            snap,
            "synthetic-fast-key",
            [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "分析图表"},
                        {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,AAAA"}},
                    ],
                }
            ],
            app.state.sessions,
            "fast_signal",
            response_model=_SampleOut,
        )
        assert result.symbol == "NVDA.US"
        assert result.score == 92
        assert captured["body"]["thinking"] == {"type": "disabled"}
        assert "response_format" not in captured["body"]
        assert isinstance(captured["body"]["messages"][-1]["content"], list)

        usage = admin.get("/api/v1/usage").json()
        assert usage["total_calls"] == 1
        assert usage["items"][0]["input_tokens"] == 1000
        assert usage["items"][0]["output_tokens"] == 500
        # 1000 * 0.2 / 1e6 + 500 * 0.6 / 1e6 = 0.0005
        assert abs(usage["known_cost"] - 0.0005) < 1e-9
    finally:
        server.shutdown()
