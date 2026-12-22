"""迁移元数据汇聚点，仅用于注册 ORM 表定义。"""

from zhangzui.modules.auth.models import InviteCode, User, UserSession
from zhangzui.modules.collector.models import CollectorJob
from zhangzui.modules.files.models import FileRecord
from zhangzui.modules.models.models import ModelBinding, ModelProfile, Secret
from zhangzui.modules.runs.models import CrewTaskOutput, Run, RunEvent
from zhangzui.modules.system.models import SystemConfig, WorkerState
from zhangzui.modules.usage.models import Usage

__all__ = [
    "User",
    "UserSession",
    "InviteCode",
    "SystemConfig",
    "WorkerState",
    "Secret",
    "ModelProfile",
    "ModelBinding",
    "FileRecord",
    "Run",
    "RunEvent",
    "CrewTaskOutput",
    "Usage",
    "CollectorJob",
]
