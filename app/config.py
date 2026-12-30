"""Configuration from environment variables only. Never hardcode API keys."""
import os
from dataclasses import dataclass

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off"}


def _env_bool(name, default=True):
    raw = os.environ.get(name)
    if raw is None:
        return default
    value = raw.strip().lower()
    if value in _TRUE:
        return True
    if value in _FALSE:
        return False
    raise ValueError("%s must be one of 1/0/true/false/yes/no/on/off" % name)


def _env_number(name, default, cast):
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        return cast(raw)
    except ValueError:
        raise ValueError("%s must be a number, got %r" % (name, raw)) from None


@dataclass
class Config:
    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    ai_timeout_s: float = 20.0
    stt_language: str = "auto"          # auto | ar-TN | ar | en-US | fr-FR
    log_level: str = "INFO"
    ble_ear_name: str = "Beru-Ear"
    ble_lip_name: str = "Beru-LipMic"
    reconnect_max_attempts: int = 5
    reconnect_base_delay_s: float = 1.0
    ai_provider: str = "openai-compatible"  # openai-compatible | offline
    ai_max_tokens: int = 220
    ai_daily_request_limit: int = 200       # cost guard
    ai_daily_token_limit: int = 200000      # cost guard (estimated+reported)
    wake_enabled: bool = True
    keep_history: bool = True

    @classmethod
    def from_env(cls):
        return cls(
            ai_api_key=os.environ.get("AI_API_KEY") or os.environ.get("OPENAI_API_KEY", ""),
            ai_base_url=os.environ.get("AI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            ai_model=os.environ.get("AI_MODEL", "gpt-4o-mini"),
            ai_timeout_s=_env_number("AI_TIMEOUT_S", 20.0, float),
            stt_language=os.environ.get("STT_LANGUAGE", "auto"),
            log_level=os.environ.get("LOG_LEVEL", "INFO"),
            ai_provider=os.environ.get("AI_PROVIDER", "openai-compatible"),
            ai_max_tokens=_env_number("AI_MAX_TOKENS", 220, int),
            ai_daily_request_limit=_env_number("AI_DAILY_REQUEST_LIMIT", 200, int),
            ai_daily_token_limit=_env_number("AI_DAILY_TOKEN_LIMIT", 200000, int),
            wake_enabled=_env_bool("WAKE_ENABLED", True),
            keep_history=_env_bool("KEEP_HISTORY", True),
        )

    def __post_init__(self):
        self.ai_base_url = (self.ai_base_url or "").strip().rstrip("/") \
            or "https://api.openai.com/v1"
        self.ai_model = (self.ai_model or "").strip() or "gpt-4o-mini"
        self.ai_provider = (self.ai_provider or "").strip().lower() \
            or "openai-compatible"
        self.stt_language = (self.stt_language or "auto").strip() or "auto"
        self.log_level = (self.log_level or "INFO").strip().upper()
        if self.ai_timeout_s <= 0:
            raise ValueError("AI_TIMEOUT_S must be > 0")
        if self.ai_max_tokens <= 0:
            raise ValueError("AI_MAX_TOKENS must be > 0")
        if self.ai_daily_request_limit < 0 or self.ai_daily_token_limit < 0:
            raise ValueError("daily AI limits must be >= 0")
        if self.reconnect_max_attempts < 1:
            raise ValueError("reconnect_max_attempts must be >= 1")
        if self.reconnect_base_delay_s < 0:
            raise ValueError("reconnect_base_delay_s must be >= 0")

    @property
    def ai_configured(self):
        return bool(self.ai_api_key)
