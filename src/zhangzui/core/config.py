from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    mysql_ip: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "zhangzui"
    mysql_password: SecretStr = SecretStr("")
    mysql_database: str = "zhangzui"

    app_secret_key: SecretStr
    bootstrap_token: SecretStr

    data_dir: Path = Path("data")
    upload_dir: Path = Path("uploads")
    skills_dir: Path = PROJECT_ROOT / "skills"

    api_host: str = "127.0.0.1"
    api_port: int = 8896
    cookie_secure: bool = False
    trusted_hosts: str = "localhost,127.0.0.1"
    session_hours: int = Field(default=168, ge=1, le=720)

    max_upload_bytes: int = Field(default=20 * 1024 * 1024, ge=1)
    max_input_chars: int = Field(default=120_000, ge=1, le=500_000)
    max_files_per_run: int = Field(default=6, ge=1, le=20)

    worker_poll_seconds: float = Field(default=1.0, ge=0.1, le=30.0)
    fast_worker_poll_seconds: float = Field(default=0.5, ge=0.1, le=15.0)
    deep_worker_timeout_seconds: int = Field(default=420, ge=30, le=3600)
    collector_poll_seconds: float = Field(default=10.0, ge=1.0, le=300.0)

    # Phase 2 external read-only connectors
    longbridge_bin: str = "longbridge"
    rsshub_base_url: str = "http://127.0.0.1:1200"
    rsshub_access_key: SecretStr = SecretStr("")

    @field_validator("app_secret_key")
    @classmethod
    def valid_key(cls, value: SecretStr) -> SecretStr:
        from cryptography.fernet import Fernet

        Fernet(value.get_secret_value().encode())
        return value

    @field_validator("bootstrap_token")
    @classmethod
    def valid_bootstrap(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 24:
            raise ValueError("BOOTSTRAP_TOKEN 至少 24 字符，请运行 scripts/init_env.py 生成")
        return value

    @property
    def database_url(self) -> URL:
        return URL.create(
            "mysql+pymysql",
            username=self.mysql_user,
            password=self.mysql_password.get_secret_value(),
            host=self.mysql_ip,
            port=self.mysql_port,
            database=self.mysql_database,
            query={"charset": "utf8mb4"},
        )

    @property
    def host_list(self) -> list[str]:
        return [value.strip() for value in self.trusted_hosts.split(",") if value.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
