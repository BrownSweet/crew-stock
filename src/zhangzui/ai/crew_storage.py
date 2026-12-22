"""CrewAI 1.15.30 MySQL 任务输出持久化：隔离每次运行，彻底避免运行期写入 SQLite。"""

from __future__ import annotations

import json
from enum import Enum
from typing import Any

from crewai import Crew
from pydantic import BaseModel, PrivateAttr
from sqlalchemy import delete, select

from zhangzui.db.base import now
from zhangzui.modules.runs.models import CrewTaskOutput


def _serialize(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if isinstance(value, Enum):
        return value.value
    return str(value)


class MySQLTaskOutputs:
    def __init__(self, sessions, run_id: str):
        self.sessions = sessions
        self.run_id = run_id

    def update(self, task_index: int, log: dict[str, Any]) -> None:
        task = log["task"]
        row_data = {
            "task_id": str(task.id),
            "task_key": getattr(task, "key", ""),
            "expected_output": task.expected_output,
            "task_index": task_index,
            "output": log["output"],
            "inputs": log.get("inputs", {}),
            "was_replayed": log.get("was_replayed", False),
            "timestamp": now(),
        }
        body = json.dumps(row_data, ensure_ascii=False, default=_serialize)
        with self.sessions.begin() as db:
            db.merge(CrewTaskOutput(run_id=self.run_id, task_index=task_index, body=body))

    def reset(self) -> None:
        with self.sessions.begin() as db:
            db.execute(delete(CrewTaskOutput).where(CrewTaskOutput.run_id == self.run_id))

    def load(self) -> list[dict[str, Any]]:
        with self.sessions() as db:
            rows = db.scalars(
                select(CrewTaskOutput)
                .where(CrewTaskOutput.run_id == self.run_id)
                .order_by(CrewTaskOutput.task_index)
            )
            return [json.loads(row.body) for row in rows]


class MySQLCrew(Crew):
    """在 Crew 初始化前接管任务输出处理器，避免生成默认 SQLite 缓存。"""

    _task_output_handler: MySQLTaskOutputs = PrivateAttr()

    def __init__(self, *, sessions, run_id: str, **kwargs):
        super().__init__(**kwargs)
        self._task_output_handler = MySQLTaskOutputs(sessions, run_id)
