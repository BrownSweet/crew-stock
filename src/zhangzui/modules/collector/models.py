from sqlalchemy import JSON, Boolean, Double, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from zhangzui.db.base import Base, new_id, now


class CollectorJob(Base):
    __tablename__ = "collector_jobs"
    __table_args__ = (Index("ix_collector_jobs_due", "enabled", "next_run_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(100))
    collector_type: Mapped[str] = mapped_column(String(64), index=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    interval_seconds: Mapped[int] = mapped_column(Integer, default=300)
    config_json: Mapped[dict] = mapped_column(JSON, default=dict)
    next_run_at: Mapped[float | None] = mapped_column(Double, default=None)
    last_run_at: Mapped[float | None] = mapped_column(Double, default=None)
    last_status: Mapped[str] = mapped_column(String(20), default="idle")
    last_message: Mapped[str | None] = mapped_column(String(500), default=None)
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0)
    alert_active: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[float] = mapped_column(Double, default=now)
    updated_at: Mapped[float] = mapped_column(Double, default=now)
