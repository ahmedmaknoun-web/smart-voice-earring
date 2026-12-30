"""Speech-to-text with Arabic/English handling.

Language strategy: explicit config wins; "auto" tries ar-TN first, then
en-US, and reports which language produced the transcript. That order can
mis-transcribe English as Arabic, and Tunisian-dialect accuracy is
unproven — set STT_LANGUAGE explicitly when you know the language.

Privacy: the optional live path uses SpeechRecognition's Google Web
Speech API, so captured audio is sent to Google for transcription,
including phrases spoken before the wake word (the wake check runs on
the transcript). Text input is always available without a microphone
or network.
"""
from .logging_setup import get_logger

log = get_logger("smart_voice_earring.stt")
ARABIC_RANGE = range(0x0600, 0x0700)


class STTError(Exception):
    pass


_FRENCH_WORDS = {"bonjour", "merci", "comment", "pourquoi", "heure",
                 "quel", "quelle", "est", "je", "tu", "vous"}


def detect_language(text):
    text = text or ""
    if any(ord(c) in ARABIC_RANGE for c in text):
        return "ar"
    words = set(text.lower().replace("?", " ").split())
    if words & _FRENCH_WORDS or any(c in text for c in "àâéèêëîïôùûç"):
        return "fr"
    return "en"


class SpeechToText:
    def __init__(self, config, recognizer=None):
        self.config = config
        self._recognizer = recognizer

    def _languages_to_try(self):
        lang = self.config.stt_language
        if lang and lang != "auto":
            return [lang]
        return ["ar-TN", "en-US"]

    def transcribe_audio(self, audio):
        """audio: SpeechRecognition AudioData. Returns (text, language)."""
        if self._recognizer is None:
            try:
                import speech_recognition as sr
                self._recognizer = sr.Recognizer()
            except ImportError as e:
                raise STTError("speech_recognition not installed") from e
        errors = []
        for lang in self._languages_to_try():
            try:
                text = self._recognizer.recognize_google(audio, language=lang)
                if text and text.strip():
                    log.info("STT ok lang=%s chars=%d", lang, len(text))
                    return text.strip(), lang
                errors.append("%s: empty transcript" % lang)
            except Exception as e:  # unknown speech / network / quota
                errors.append("%s: %s" % (lang, type(e).__name__))
                if type(e).__name__ == "RequestError":
                    break   # network/quota: another language will not help
        raise STTError("speech not recognized (" + "; ".join(errors) + ")")

    @staticmethod
    def transcribe_text(text):
        text = (text or "").strip()
        if not text:
            raise STTError("empty transcript")
        return text, detect_language(text)
