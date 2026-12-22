"""OpenAI 兼容多模态模型网关：支持图文输入、非思考模式、容错 JSON 校验与用量落库。"""

from __future__ import annotations

import json
import re
from time import perf_counter
from typing import Any

from openai import APITimeoutError, AuthenticationError, OpenAI

from zhangzui.core.errors import AppError
from zhangzui.modules.usage.service import record_usage

_FENCED_JSON_RE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL | re.IGNORECASE)


def _normalize_messages(messages: list[dict[str, Any]] | str) -> list[dict[str, Any]]:
    if isinstance(messages, str):
        return [{"role": "user", "content": messages}]
    normalized = []
    for item in messages:
        role = item.get("role", "user")
        content = item.get("content", "")
        normalized.append({"role": role, "content": content})
    return normalized


def _parse_json_model(text: str, response_model: type) -> Any:
    raw = text.strip()
    candidates = [raw]
    fenced = _FENCED_JSON_RE.search(raw)
    if fenced:
        candidates.append(fenced.group(1).strip())
    start, end = raw.find("{"), raw.rfind("}")
    if start >= 0 and end > start:
        candidates.append(raw[start : end + 1])
    for candidate in candidates:
        try:
            return response_model.model_validate_json(candidate)
        except ValueError:
            continue
    raise AppError("invalid_model_output", "模型结果未通过结构校验")


def complete(
    snapshot: dict[str, Any],
    key: str,
    messages: list[dict[str, Any]] | str,
    sessions,
    purpose: str,
    run_id: str | None = None,
    response_model: type | None = None,
    max_tokens: int | None = None,
) -> Any:
    started, usage, status = perf_counter(), None, "failed"
    usage_id = record_usage(sessions, snapshot, purpose, run_id, 0.0, "pending")
    resolved_max_tokens = max_tokens or int(snapshot.get("default_max_tokens") or 8192)
    try:
        payload_messages = _normalize_messages(messages)
        params: dict[str, Any] = {}
        if snapshot.get("disable_thinking"):
            params["extra_body"] = {"thinking": {"type": "disabled"}}
        if response_model is not None:
            schema_prompt = (
                "仅返回严格符合以下 JSON Schema 的单个 JSON 对象，不要包含 Markdown 代码块或多余说明；"
                "未知可选字段留空或 null，严禁编造。\n"
                + json.dumps(response_model.model_json_schema(), ensure_ascii=False)
            )
            payload_messages = [{"role": "system", "content": schema_prompt}, *payload_messages]
            if not snapshot.get("disable_thinking"):
                params["response_format"] = {"type": "json_object"}

        with OpenAI(
            api_key=key,
            base_url=snapshot["base_url"],
            timeout=float(snapshot.get("timeout_seconds") or 120),
            max_retries=0,
        ) as client:
            response = client.chat.completions.create(
                model=snapshot["model"],
                messages=payload_messages,
                max_tokens=resolved_max_tokens,
                **params,
            )
        usage = response.usage
        if not response.choices or not response.choices[0].message.content:
            raise AppError("empty_model_response", "模型未返回有效内容")
        choice = response.choices[0]
        if choice.finish_reason == "length":
            raise AppError("model_output_truncated", "模型输出达到长度上限，请调大 max_tokens 或缩短输入")
        text = choice.message.content
        result = _parse_json_model(text, response_model) if response_model is not None else text
        status = "succeeded"
        return result
    except AppError:
        raise
    except APITimeoutError:
        raise AppError("model_timeout", "模型调用超时，请核对配置后手动重试", 504) from None
    except AuthenticationError:
        raise AppError("model_auth_failed", "模型认证失败，请检查 API Key", 502) from None
    except Exception:
        raise AppError("model_call_failed", "模型调用失败，请检查地址、模型名称及服务状态", 502) from None
    finally:
        record_usage(
            sessions,
            snapshot,
            purpose,
            run_id,
            (perf_counter() - started) * 1000,
            status,
            usage,
            usage_id=usage_id,
        )


def make_llm(
    snapshot: dict[str, Any],
    key: str,
    sessions,
    purpose: str,
    run_id: str | None = None,
    max_tokens: int | None = None,
):
    """惰性构造 CrewAI 1.15.30 兼容 BaseLLM，保持 API 启动不依赖 CrewAI 运行时。"""
    from crewai import BaseLLM
    from crewai.llms.base_llm import LLMCallType, llm_call_context

    class GatewayLLM(BaseLLM):
        def __init__(self):
            super().__init__(model=snapshot["model"], temperature=0.2)

        def call(
            self,
            messages,
            tools=None,
            callbacks=None,
            available_functions=None,
            from_task=None,
            from_agent=None,
            response_model=None,
            **kwargs,
        ):
            normalized = _normalize_messages(messages)
            with llm_call_context():
                self._emit_call_started_event(
                    messages=normalized,
                    tools=tools,
                    callbacks=callbacks,
                    available_functions=available_functions,
                    from_task=from_task,
                    from_agent=from_agent,
                )
                try:
                    result = complete(
                        snapshot,
                        key,
                        normalized,
                        sessions,
                        purpose,
                        run_id=run_id,
                        response_model=response_model,
                        max_tokens=max_tokens,
                    )
                    raw = result.model_dump_json() if hasattr(result, "model_dump_json") else str(result)
                    self._emit_call_completed_event(
                        response=raw,
                        call_type=LLMCallType.LLM_CALL,
                        from_task=from_task,
                        from_agent=from_agent,
                    )
                    return result
                except AppError:
                    self._emit_call_failed_event(
                        error="模型调用失败",
                        from_task=from_task,
                        from_agent=from_agent,
                    )
                    raise

        def supports_function_calling(self) -> bool:
            return False

        def supports_stop_words(self) -> bool:
            return False

    return GatewayLLM()
