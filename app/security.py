"""Privacy/security helpers (V3). Voiceprint is never authentication."""
import hashlib
import re
import secrets


class PrivacySettings:
    def __init__(self, keep_history=True, store_audio=False,
                 private_mode=False):
        self.keep_history = keep_history
        self.store_audio = store_audio      # default: never store audio
        self.private_mode = private_mode    # mic hard-off, nothing sent

    def status(self):
        return {"keep_history": self.keep_history,
                "store_audio": self.store_audio,
                "private_mode": self.private_mode}


def redact(text):
    """Strip likely secrets from log lines."""
    text = str(text)
    text = re.sub(r"(sk-[A-Za-z0-9_-]{8,})", "[REDACTED]", text)
    text = re.sub(r"(Bearer\s+)[A-Za-z0-9._-]+", r"\1[REDACTED]", text)
    text = re.sub(r"(?i)((?:api[_-]?key|access[_-]?token|password|secret)"
                  r"\s*[=:]\s*)\S+", r"\1[REDACTED]", text)
    return text


class PairingRegistry:
    """Allowlist of paired device names/addresses (hashed addresses)."""

    def __init__(self):
        self._allowed = set()

    @staticmethod
    def _hash(address):
        return hashlib.sha256(str(address).encode()).hexdigest()

    def pair(self, name, address):
        if not name or not address:
            raise ValueError("pairing needs a device name and address")
        self._allowed.add((name, self._hash(address)))

    def is_allowed(self, name, address):
        return (name, self._hash(address)) in self._allowed

    def unpair_all(self):
        self._allowed.clear()


def new_session_token():
    return secrets.token_urlsafe(24)
