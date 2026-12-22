from urllib.parse import urlsplit

from pydantic import BaseModel, Field, field_validator

from zhangzui.core.errors import AppError
from zhangzui.core.security import cipher
from zhangzui.modules.models.models import ModelProfile, Secret


class ProfileInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    base_url: str = Field(max_length=500)
    model: str = Field(min_length=1, max_length=120)
    api_key: str | None = Field(default=None, max_length=4096)
    timeout_seconds: float = Field(default=120.0, ge=5.0, le=600.0)
    default_max_tokens: int = Field(default=8192, ge=256, le=65536)
    supports_vision: bool = False
    disable_thinking: bool = False
    input_price: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    output_price: float | None = Field(default=None, ge=0, allow_inf_nan=False)

    @field_validator("name", "model")
    @classmethod
    def strip_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("不能为空")
        return value.strip()

    @field_validator("base_url")
    @classmethod
    def check_url(cls, value: str) -> str:
        value = value.strip().rstrip("/")
        url = urlsplit(value)
        if (
            url.scheme not in {"http", "https"}
            or not url.hostname
            or url.username
            or url.password
            or url.query
            or url.fragment
        ):
            raise ValueError("请提供无凭据、无查询参数的 http(s) API 根地址，例如 https://api.deepseek.com/v1")
        return value


def public_profile(profile: ModelProfile) -> dict:
    return {
        "id": profile.id,
        "name": profile.name,
        "base_url": profile.base_url,
        "model": profile.model,
        "has_key": True,
        "timeout_seconds": profile.timeout_seconds,
        "default_max_tokens": profile.default_max_tokens,
        "supports_vision": profile.supports_vision,
        "disable_thinking": profile.disable_thinking,
        "input_price": profile.input_price,
        "output_price": profile.output_price,
    }


def save_profile(db, settings, body: ProfileInput, profile: ModelProfile | None = None) -> dict:
    values = body.model_dump(exclude={"api_key"})
    if body.api_key and body.api_key.strip():
        secret = Secret(ciphertext=cipher(settings).encrypt(body.api_key.strip().encode()).decode())
        db.add(secret)
        db.flush()
        values["secret_id"] = secret.id
    elif profile is None:
        raise AppError("key_required", "新增模型必须填写 API Key")

    if profile is None:
        profile = ModelProfile(**values)
        db.add(profile)
    else:
        for name, value in values.items():
            setattr(profile, name, value)
    db.commit()
    return public_profile(profile)


def snapshot(profile: ModelProfile) -> dict:
    return public_profile(profile)


def read_key(db, settings, secret_id: str) -> str:
    secret = db.get(Secret, secret_id)
    if not secret:
        raise AppError("credential_missing", "模型凭据不可用")
    return cipher(settings).decrypt(secret.ciphertext.encode()).decode()
