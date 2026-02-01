from __future__ import annotations

from pathlib import Path
from typing import Final, Literal, TypeAlias

from pydantic import BaseModel, NonNegativeInt, PositiveInt, PostgresDsn
from pydantic_extra_types.phone_numbers import PhoneNumber
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine.url import URL

EnvType: TypeAlias = Literal["dev", "prod", "preprod", "test"]
ServerName: TypeAlias = Literal["gunicorn", "uvicorn"]
LogLevel: TypeAlias = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL", 10, 20, 30, 40, 50]

BASE_DIR: Final[Path] = Path(__file__).resolve().parent.parent

COOKIE_ACCESS_TOKEN_NAME: Final = "access_token"  # noqa: S105
COOKIE_REFRESH_TOKEN_NAME: Final = "refresh_token"  # noqa: S105


class ServerConfig(BaseModel):
    class UvicornConfig(BaseModel):
        host: str = "localhost"
        port: PositiveInt = 8000
        reload: bool = True

    class GunicornConfig(BaseModel):
        host: str = "localhost"
        port: PositiveInt = 8000
        workers: PositiveInt = 1
        timeout: PositiveInt = 900

    name: ServerName
    uvicorn: UvicornConfig
    gunicorn: GunicornConfig
    log_level: LogLevel


class DatabaseConfig(BaseModel):
    driver: PostgresDsn = "postgresql+asyncpg"
    host: str = "127.0.0.1"
    port: PositiveInt = 5432
    name: str
    user: str
    password: str

    @property
    def url(self) -> URL:
        return URL.create(
            host=self.host,
            port=self.port,
            database=self.name,
            username=self.user,
            password=self.password,
            drivername=self.driver,
        )

    echo: bool = False
    echo_pool: bool = False
    pool_size: PositiveInt = 50
    max_overflow: PositiveInt = 10


class JWTConfig(BaseModel):
    secret_key: str
    algorithm: str
    access_token_expire_minutes: PositiveInt
    refresh_token_expire_minutes: PositiveInt


class AppConfig(BaseModel):
    class ApiConfig(BaseModel):
        tokens: list[str]

    name: str = "RMG"
    api: ApiConfig
    log_level: LogLevel


class ObservabilityConfig(BaseModel):
    class PyroscopeConfig(BaseModel):
        host: str = "localhost"
        port: PositiveInt = 4040

    pyroscope: PyroscopeConfig = PyroscopeConfig()


class Settings(BaseSettings):
    server: ServerConfig
    env: EnvType
    db: DatabaseConfig
    jwt: JWTConfig
    app: AppConfig
    observability: ObservabilityConfig = ObservabilityConfig()

    model_config = SettingsConfigDict(
        case_sensitive=False,
        env_nested_delimiter="__",
        env_file=BASE_DIR / ".env",
        extra="ignore",
    )


settings = Settings()
