"""App settings, read from environment variables (and a local .env file)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _str(name: str, default: str = "") -> str:
    """Env var with a default that also applies when the variable is set but empty."""
    value = (os.getenv(name) or "").strip()
    return value or default


def _list(name: str, default: str) -> list[str]:
    raw = os.getenv(name) or default
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    gemini_models: list[str]
    gemini_embed_model: str
    groq_api_key: str
    groq_model: str
    tavily_api_key: str
    virustotal_api_key: str
    database_url: str
    telegram_bot_token: str
    telegram_webhook_secret: str
    public_url: str
    offline: bool
    demo_fixtures: bool
    rate_limit_per_10min: int
    agent_timeout: float
    mca_csv_path: str
    report_salt: str
    max_upload_mb: int

    @property
    def has_llm(self) -> bool:
        return bool(self.gemini_api_key or self.groq_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings(
        gemini_api_key=_str("GEMINI_API_KEY", ""),
        # First model is tried first; the rest are fallbacks if it is missing or rate-limited.
        gemini_models=_list("GEMINI_MODELS", "gemini-3.5-flash-lite,gemini-3.8-flash,gemini-2.5-flash"),
        gemini_embed_model=_str("GEMINI_EMBED_MODEL", "gemini-embedding-001"),
        groq_api_key=_str("GROQ_API_KEY", ""),
        groq_model=_str("GROQ_MODEL", "llama-3.3-70b-versatile"),
        tavily_api_key=_str("TAVILY_API_KEY", ""),
        virustotal_api_key=_str("VIRUSTOTAL_API_KEY", ""),
        database_url=_str("DATABASE_URL", "sqlite:///./interncheck.db"),
        telegram_bot_token=_str("TELEGRAM_BOT_TOKEN", ""),
        telegram_webhook_secret=_str("TELEGRAM_WEBHOOK_SECRET", ""),
        public_url=_str("PUBLIC_URL", "").rstrip("/"),
        offline=_bool("OFFLINE", False),
        demo_fixtures=_bool("DEMO_FIXTURES", True),
        rate_limit_per_10min=int(_str("RATE_LIMIT_PER_10MIN", "30")),
        agent_timeout=float(_str("AGENT_TIMEOUT_SECONDS", "25")),
        mca_csv_path=_str("MCA_CSV_PATH", ""),
        report_salt=_str("REPORT_SALT", "interncheck-default-salt-change-me"),
        max_upload_mb=int(_str("MAX_UPLOAD_MB", "8")),
    )
