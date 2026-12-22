"""工作流注册中心与统一 WorkflowContext 契约（支持 fast / deep 双通道与多槽位模型）。"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from zhangzui.core.errors import AppError

QueueName = Literal["fast", "deep"]


@dataclass
class WorkflowContext:
    run_id: str
    queue: QueueName
    payload: dict[str, Any]
    source_text: str
    settings: Any
    sessions: Any
    llm: Any
    complete: Callable[..., Any]
    llm_for: Callable[[str], Any]
    complete_for: Callable[..., Any]
    progress: Callable[[str, str], None]


@dataclass(frozen=True)
class Workflow:
    id: str
    version: str
    name: str
    description: str
    purpose: str
    queue: QueueName
    execute: Callable[[WorkflowContext], dict[str, Any]]
    extra_purposes: tuple[str, ...] = ()
    accepts_images: bool = False


class Registry(dict[str, Workflow]):
    def register(self, workflow: Workflow) -> None:
        if workflow.id in self:
            raise ValueError(f"重复注册工作流：{workflow.id}")
        self[workflow.id] = workflow

    def require(self, workflow_id: str) -> Workflow:
        if workflow_id not in self:
            raise AppError("unknown_workflow", "工作流不存在", 404)
        return self[workflow_id]

    def catalog(self) -> list[dict[str, Any]]:
        return [
            {
                "id": item.id,
                "version": item.version,
                "name": item.name,
                "description": item.description,
                "purpose": item.purpose,
                "extra_purposes": list(item.extra_purposes),
                "queue": item.queue,
                "accepts_images": item.accepts_images,
            }
            for item in self.values()
        ]
