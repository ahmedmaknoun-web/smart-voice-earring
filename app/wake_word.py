"""Wake-word 'Beru' detection (V3): token-exact, cooldown, modes.

Text-level detector for the phone loop. A real always-on acoustic model
(openWakeWord / Porcupine / on-device) is a hardware-phase choice; its
accuracy in noise is NOT claimed here. This layer reduces false activations
vs V2 substring matching and supports disable + push-to-talk.
"""
import time

from .protocol import tokenize

WAKE_TOKENS = {"beru", "بيرو", "بيروو"}


class WakeWordDetector:
    def __init__(self, enabled=True, cooldown_s=2.0, push_to_talk=False,
                 clock=time.monotonic):
        self.enabled = enabled
        self.cooldown_s = cooldown_s
        self.push_to_talk = push_to_talk
        self._clock = clock
        self._last_fire = -1e9
        self.fires = 0
        self.rejected_cooldown = 0

    def detect(self, text):
        if not (text or "").strip():
            return False
        if self.push_to_talk:
            return True            # user explicitly pressed; no wake needed
        if not self.enabled:
            return False
        if not any(t in WAKE_TOKENS for t in tokenize(text)):
            return False
        now = self._clock()
        if now - self._last_fire < self.cooldown_s:
            self.rejected_cooldown += 1
            return False
        self._last_fire = now
        self.fires += 1
        return True

    def reset_cooldown(self):
        self._last_fire = -1e9

    def status(self):
        return {"enabled": self.enabled, "push_to_talk": self.push_to_talk,
                "fires": self.fires, "rejected_cooldown": self.rejected_cooldown}
