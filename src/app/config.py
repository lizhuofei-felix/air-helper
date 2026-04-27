from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = Field(default="development", alias="APP_ENV")
    app_host: str = Field(default="127.0.0.1", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")
    app_title: str = Field(
        default="Hong Kong Environmental Health Assistant",
        alias="APP_TITLE",
    )
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openrouter_api_key: str = Field(default="", alias="OPENROUTER_API_KEY")
    openrouter_model: str = Field(
        default="openai/gpt-4.1-mini",
        alias="OPENROUTER_MODEL",
    )
    openrouter_base_url: str = Field(
        default="https://openrouter.ai/api/v1",
        alias="OPENROUTER_BASE_URL",
    )
    openrouter_site_url: str = Field(
        default="http://127.0.0.1:8000",
        alias="OPENROUTER_SITE_URL",
    )
    openrouter_app_name: str = Field(
        default="HK Environmental Health Assistant",
        alias="OPENROUTER_APP_NAME",
    )
    repository_cache_ttl_seconds: int = Field(
        default=120,
        alias="REPOSITORY_CACHE_TTL_SECONDS",
    )
    openrouter_status_ttl_seconds: int = Field(
        default=90,
        alias="OPENROUTER_STATUS_TTL_SECONDS",
    )
    default_language: str = Field(default="en", alias="DEFAULT_LANGUAGE")
    data_root: str = Field(default="data", alias="DATA_ROOT")

    model_config = SettingsConfigDict(
        env_file=(".env", "openrouter.env"),
        env_file_encoding="utf-8",
        populate_by_name=True,
        extra="ignore",
    )

    @property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parents[2]

    @property
    def templates_dir(self) -> Path:
        return Path(__file__).resolve().parent / "templates"

    @property
    def static_dir(self) -> Path:
        return Path(__file__).resolve().parent / "static"

    @property
    def data_dir(self) -> Path:
        return self.project_root / self.data_root

    @property
    def effective_openrouter_api_key(self) -> str:
        file_config = self._read_openrouter_text_config()
        if file_config.get("OPENROUTER_API_KEY"):
            return file_config["OPENROUTER_API_KEY"]
        return self.openrouter_api_key

    @property
    def effective_openrouter_model(self) -> str:
        file_config = self._read_openrouter_text_config()
        if file_config.get("OPENROUTER_MODEL"):
            return file_config["OPENROUTER_MODEL"]
        return self.openrouter_model

    @property
    def effective_openrouter_base_url(self) -> str:
        file_config = self._read_openrouter_text_config()
        if file_config.get("OPENROUTER_BASE_URL"):
            return file_config["OPENROUTER_BASE_URL"]
        return self.openrouter_base_url

    @property
    def effective_openrouter_site_url(self) -> str:
        file_config = self._read_openrouter_text_config()
        if file_config.get("OPENROUTER_SITE_URL"):
            return file_config["OPENROUTER_SITE_URL"]
        return self.openrouter_site_url

    @property
    def effective_openrouter_app_name(self) -> str:
        file_config = self._read_openrouter_text_config()
        if file_config.get("OPENROUTER_APP_NAME"):
            return file_config["OPENROUTER_APP_NAME"]
        return self.openrouter_app_name

    def _read_openrouter_text_config(self) -> dict[str, str]:
        path = self.project_root / "openrouter.txt"
        if not path.exists():
            return {}

        config: dict[str, str] = {}
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            config[key.strip()] = value.strip()
        return config


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
