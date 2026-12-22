from sqlalchemy import Double, Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from zhangzui.db.base import Base


class SystemConfig(Base):
    __tablename__ = "system_config"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    project_name: Mapped[str] = mapped_column(String(80), default="张嘴")
    subtitle: Mapped[str] = mapped_column(String(160), default="港美股与加密货币投研及信号引擎")
    icon: Mapped[bytes | None] = mapped_column(LargeBinary, default=None)
    icon_type: Mapped[str | None] = mapped_column(String(40), default=None)


class WorkerState(Base):
    __tablename__ = "worker_state"

    name: Mapped[str] = mapped_column(String(32), primary_key=True)  # worker_fast | worker_deep | collector
    heartbeat_at: Mapped[float] = mapped_column(Double, default=0.0)
    active_task_id: Mapped[str | None] = mapped_column(String(64), default=None)
    status: Mapped[str] = mapped_column(String(20), default="idle")
    detail: Mapped[str | None] = mapped_column(String(240), default=None)
