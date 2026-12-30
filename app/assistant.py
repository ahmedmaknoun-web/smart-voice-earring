"""Assistant V3: async-first state machine (fixes V2 async mismatch).

IDLE --"beru"--> LISTENING --question--> ANSWERING --> IDLE
Any state --"end"--> OFF. Private mode hard-blocks mic/AI.
Sync handle_text() kept for CLI/tests; async path awaits device + AI.
"""
import asyncio
import inspect

from .ai import AIError
from .logging_setup import get_logger
from .protocol import BeruState, is_stop_word, tokenize
from .security import PrivacySettings
from .voiceprint import Voiceprint
from .wake_word import WAKE_TOKENS, WakeWordDetector

log = get_logger("smart_voice_earring.assistant")
ERROR_REPLY_AR = "صار مشكل، عاود جرّب بعد شوية."


class Assistant:
    def __init__(self, ai_engine, tts=None, device=None, voiceprint=None,
                 wake=None, privacy=None):
        self.ai = ai_engine
        self.tts = tts
        self.device = device          # BluetoothManager or SimulatedDevice
        self.voiceprint = voiceprint or Voiceprint(None)
        self.wake = wake or WakeWordDetector()
        self.privacy = privacy or PrivacySettings()
        self.state = BeruState.IDLE

    @property
    def mic_active(self):
        """Derived, so toggling private mode can never leave it stale."""
        return (self.state == BeruState.LISTENING
                and not self.privacy.private_mode)

    async def _set_state_async(self, state):
        self.state = state
        if self.device is not None:
            try:
                result = self.device.send_control(state)
                if inspect.isawaitable(result):
                    await result
            except Exception as e:
                log.warning("device control failed: %s", e)

    def _set_state(self, state):
        self.state = state
        if self.device is not None:
            try:
                result = self.device.send_control(state)
                if inspect.iscoroutine(result):
                    result.close()   # sync path: use handle_text_async for BLE
                    log.warning("async device in sync path; control skipped")
            except Exception as e:
                log.warning("device control failed: %s", e)

    async def set_private_mode_async(self, enabled):
        """Private mode is a hard mic-off: entering it leaves LISTENING
        immediately and tells the device; leaving it stays OFF until the
        next wake word, so the mic never reopens by itself."""
        self.privacy.private_mode = bool(enabled)
        if enabled and self.state != BeruState.OFF:
            await self._set_state_async(BeruState.OFF)
        return self.privacy.status()

    def set_private_mode(self, enabled):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self.set_private_mode_async(enabled))
        raise RuntimeError("inside event loop: use set_private_mode_async")

    @staticmethod
    def _question_after_wake(text):
        """Text after the wake token in the same utterance, or None.
        "beru, what time is it?" should ask the question, not drop it."""
        tokens = tokenize(text)
        for i, token in enumerate(tokens):
            if token in WAKE_TOKENS:
                rest = tokens[i + 1:]
                return " ".join(rest) if rest else None
        return None

    async def _answer(self, text):
        await self._set_state_async(BeruState.ANSWERING)
        try:
            answer = await asyncio.to_thread(self.ai.answer, text)
        except AIError as e:
            log.warning("AI failed: %s", e)
            answer = ERROR_REPLY_AR
        except Exception:
            log.exception("unexpected AI failure")
            answer = ERROR_REPLY_AR
        await self._set_state_async(BeruState.IDLE)
        return self._reply(answer)

    async def handle_text_async(self, text, voice_profile=None):
        text = (text or "").strip()
        if not text:
            return None
        if is_stop_word(text):
            await self._set_state_async(BeruState.OFF)
            return self._reply("تمام، تسكرت. قول beru باش نرجع.")
        if self.privacy.private_mode:
            return None               # mic off: nothing processed or sent
        if self.state in (BeruState.IDLE, BeruState.OFF):
            if not self.wake.detect(text):
                return None
            if not self.voiceprint.matches(voice_profile):
                self.wake.reset_cooldown()
                log.info("wake rejected by experimental voiceprint gate")
                return None
            question = self._question_after_wake(text)
            if question is None and self.wake.push_to_talk:
                question = text       # explicit press: utterance is the ask
            if question:
                if is_stop_word(question):
                    await self._set_state_async(BeruState.OFF)
                    return self._reply("تمام، تسكرت. قول beru باش نرجع.")
                return await self._answer(question)
            await self._set_state_async(BeruState.LISTENING)
            return self._reply("نعم يا صديقي، نسمعك.")
        if self.state == BeruState.LISTENING:
            return await self._answer(text)
        return None

    def handle_text(self, text, voice_profile=None):
        """Sync wrapper (CLI/tests/simulated device)."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self.handle_text_async(text, voice_profile))
        raise RuntimeError("inside event loop: use handle_text_async")

    def _reply(self, text):
        if self.tts is not None:
            try:
                self.tts.speak(text)
            except Exception as e:
                log.warning("TTS failed: %s", type(e).__name__)
        return text

    def status(self):
        device = None
        if self.device is not None:
            try:
                device = self.device.status()
            except Exception:
                device = None
        return {"state": self.state.name, "mic_active": self.mic_active,
                "ai_configured": getattr(self.ai.config, "ai_configured", False),
                "ai": self.ai.status() if hasattr(self.ai, "status") else None,
                "wake": self.wake.status(), "privacy": self.privacy.status(),
                "device": device}
