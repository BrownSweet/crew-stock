from sqlalchemy import Double, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from zhangzui.db.base import Base, new_id, now


class Usage(Base):
    __tablename__ = "model_usage"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    run_id: Mapped[str | None] = mapped_column(ForeignKey("runs.id"), index=True, default=None)
    profile_id: Mapped[str] = mapped_column(String(36))
    model: Mapped[str] = mapped_column(String(120))
    purpose: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20))
    input_tokens: Mapped[int | None] = mapped_column(Integer, default=None)
    output_tokens: Mapped[int | None] = mapped_column(Integer, default=None)
    estimated_cost: Mapped[float | None] = mapped_column(Double, default=None)
    currency: Mapped[str] = mapped_column(String(8), default="USD")
    duration_ms: Mapped[float] = mapped_column(Double)
    created_at: Mapped[float] = mapped_column(Double, default=now)
