from sqlalchemy import Boolean, Double, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from zhangzui.db.base import Base, new_id, now


class Secret(Base):
    __tablename__ = "model_secrets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    ciphertext: Mapped[str] = mapped_column(Text)


class ModelProfile(Base):
    __tablename__ = "model_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(80))
    base_url: Mapped[str] = mapped_column(String(500))
    model: Mapped[str] = mapped_column(String(120))
    secret_id: Mapped[str] = mapped_column(ForeignKey("model_secrets.id"))
    timeout_seconds: Mapped[float] = mapped_column(Double, default=120.0)
    default_max_tokens: Mapped[int] = mapped_column(Integer, default=8192)
    supports_vision: Mapped[bool] = mapped_column(Boolean, default=False)
    disable_thinking: Mapped[bool] = mapped_column(Boolean, default=False)
    input_price: Mapped[float | None] = mapped_column(Double, default=None)
    output_price: Mapped[float | None] = mapped_column(Double, default=None)
    created_at: Mapped[float] = mapped_column(Double, default=now)


class ModelBinding(Base):
    __tablename__ = "model_bindings"

    purpose: Mapped[str] = mapped_column(String(80), primary_key=True)
    profile_id: Mapped[str] = mapped_column(ForeignKey("model_profiles.id"))
