"""Configuration from environment variables only. Never hardcode API keys."""
import os
from dataclasses import dataclass


@dataclass
class Config:
    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    ai_timeout_s: float = 20.0
    stt_language: str = "auto"          # auto | ar-TN | ar | en-US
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
            ai_timeout_s=float(os.environ.get("AI_TIMEOUT_S", "20")),
            stt_language=os.environ.get("STT_LANGUAGE", "auto"),
            log_level=os.environ.get("LOG_LEVEL", "INFO"),
            ai_provider=os.environ.get("AI_PROVIDER", "openai-compatible"),
            ai_max_tokens=int(os.environ.get("AI_MAX_TOKENS", "220")),
            ai_daily_request_limit=int(os.environ.get("AI_DAILY_REQUEST_LIMIT", "200")),
            ai_daily_token_limit=int(os.environ.get("AI_DAILY_TOKEN_LIMIT", "200000")),
            wake_enabled=os.environ.get("WAKE_ENABLED", "1") != "0",
            keep_history=os.environ.get("KEEP_HISTORY", "1") != "0",
        )

    @property
    def ai_configured(self):
        return bool(self.ai_api_key)
