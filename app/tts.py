"""Text-to-speech: pyttsx3 if installed, else print (never silently fail)."""
from .logging_setup import get_logger
from .stt import detect_language

log = get_logger("smart_voice_earring.tts")


class TextToSpeech:
    def __init__(self, engine=None, printer=print):
        self._engine = engine
        self._printer = printer
        self._tried = engine is not None

    def _ensure_engine(self):
        if not self._tried:
            self._tried = True
            try:
                import pyttsx3
                self._engine = pyttsx3.init()
            except Exception as e:
                log.warning("TTS engine unavailable (%s); printing instead",
                            type(e).__name__)
                self._engine = None
        return self._engine

    def speak(self, text):
        text = (text or "").strip()
        if not text:
            return False
        self._printer("beru:", text)
        engine = self._ensure_engine()
        if engine is None:
            return False
        try:
            engine.say(text)
            engine.runAndWait()
            return True
        except Exception as e:
            log.warning("TTS failed (%s); printing from now on",
                        type(e).__name__)
            self._engine = None
            return False

    @staticmethod
    def language_of(text):
        return detect_language(text)
