from sqlalchemy import JSON, Double, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import Mapped, mapped_column

from zhangzui.db.base import Base, new_id, now


class Run(Base):
    __tablename__ = "runs"
    __table_args__ = (
        Index("ix_runs_queue_status", "queue", "status", "created_at"),
        Index("ix_runs_created_at", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    queue: Mapped[str] = mapped_column(String(16), default="deep")  # fast | deep
    workflow_id: Mapped[str] = mapped_column(String(80))
    workflow_version: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), default="queued")
    input_payload: Mapped[dict] = mapped_column(JSON)
    model_snapshot: Mapped[dict] = mapped_column(JSON)
    secret_id: Mapped[str] = mapped_column(ForeignKey("model_secrets.id"))
    retry_of: Mapped[str | None] = mapped_column(ForeignKey("runs.id"), default=None)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id"), default=None)
    result: Mapped[dict | None] = mapped_column(JSON, default=None)
    markdown: Mapped[str | None] = mapped_column(Text().with_variant(LONGTEXT(), "mysql"), default=None)
    error: Mapped[str | None] = mapped_column(String(500), default=None)
    created_at: Mapped[float] = mapped_column(Double, default=now)
    started_at: Mapped[float | None] = mapped_column(Double, default=None)
    finished_at: Mapped[float | None] = mapped_column(Double, default=None)


class RunEvent(Base):
    __tablename__ = "run_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id"), index=True)
    kind: Mapped[str] = mapped_column(String(40))
    message: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[float] = mapped_column(Double, default=now)


class CrewTaskOutput(Base):
    __tablename__ = "crew_task_outputs"

    run_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    task_index: Mapped[int] = mapped_column(Integer, primary_key=True)
    body: Mapped[str] = mapped_column(Text().with_variant(LONGTEXT(), "mysql"))
