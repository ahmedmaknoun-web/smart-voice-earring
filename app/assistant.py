"""Assistant V3: async-first state machine (fixes V2 async mismatch).

IDLE --"beru"--> LISTENING --question--> ANSWERING --> IDLE
Any state --"end"--> OFF. Private mode hard-blocks mic/AI.
Sync handle_text() kept for CLI/tests; async path awaits device + AI.
"""
import asyncio
import inspect

from .ai import AIError
from .logging_setup import get_logger
from .protocol import BeruState, is_stop_word
from .security import PrivacySettings
from .voiceprint import Voiceprint
from .wake_word import WakeWordDetector

log = get_logger("beru.assistant")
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
        self.mic_active = False

    async def _set_state_async(self, state):
        self.state = state
        self.mic_active = state == BeruState.LISTENING and \
            not self.privacy.private_mode
        if self.device is not None:
            try:
                result = self.device.send_control(state)
                if inspect.isawaitable(result):
                    await result
            except Exception as e:
                log.warning("device control failed: %s", e)

    def _set_state(self, state):
        self.state = state
        self.mic_active = state == BeruState.LISTENING and \
            not self.privacy.private_mode
        if self.device is not None:
            try:
                result = self.device.send_control(state)
                if inspect.iscoroutine(result):
                    result.close()   # sync path: use handle_text_async for BLE
                    log.warning("async device in sync path; control skipped")
            except Exception as e:
                log.warning("device control failed: %s", e)

    async def handle_text_async(self, text, voice_profile=None):
        text = (text or "").strip()
        if not text:
            return None
        if self.privacy.private_mode and not is_stop_word(text):
            return None               # mic off: nothing processed or sent
        if is_stop_word(text):
            await self._set_state_async(BeruState.OFF)
            return self._reply("تمام، تسكرت. قول beru باش نرجع.")
        if self.state in (BeruState.IDLE, BeruState.OFF):
            if not self.wake.detect(text):
                return None
            if not self.voiceprint.matches(voice_profile):
                self.wake.reset_cooldown()
                log.info("wake rejected by experimental voiceprint gate")
                return None
            await self._set_state_async(BeruState.LISTENING)
            return self._reply("نعم يا صديقي، نسمعك.")
        if self.state == BeruState.LISTENING:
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
            self.tts.speak(text)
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
