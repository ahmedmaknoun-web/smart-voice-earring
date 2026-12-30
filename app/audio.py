"""Audio input: text (stdlib), WAV files, optional microphone. VAD helper."""
import math
import struct
import wave


class AudioError(Exception):
    pass


def frame_energy(samples):
    if not samples:
        return 0.0
    return math.sqrt(sum(s * s for s in samples) / len(samples))


def is_voice_active(samples, threshold=0.02):
    return frame_energy(samples) >= threshold


def read_wav_mono(path):
    """Return (samples float -1..1, sample_rate) from a 16-bit WAV."""
    try:
        with wave.open(path, "rb") as w:
            rate, channels, width, frames = (w.getframerate(), w.getnchannels(),
                                             w.getsampwidth(), w.getnframes())
            raw = w.readframes(frames)
    except (OSError, wave.Error) as e:
        raise AudioError("cannot read WAV: %s" % e) from e
    if width != 2:
        raise AudioError("only 16-bit WAV supported, got %d bytes/sample" % width)
    if channels < 1:
        raise AudioError("WAV has no channels")
    raw = raw[:len(raw) - (len(raw) % 2)]       # drop a truncated byte
    ints = struct.unpack("<%dh" % (len(raw) // 2), raw)
    if channels > 1:                              # downmix, do not drop
        usable = len(ints) - (len(ints) % channels)
        ints = [sum(ints[i:i + channels]) / channels
                for i in range(0, usable, channels)]
    return [s / 32768.0 for s in ints], rate


def samples_to_8bit_pcm(samples):
    return bytes(max(0, min(255, int(round(s * 127)) + 128)) for s in samples)


class MicrophoneInput:
    """Optional live mic via SpeechRecognition. Raises AudioError if absent."""

    def __init__(self):
        try:
            import speech_recognition as sr
        except ImportError as e:
            raise AudioError("speech_recognition not installed") from e
        self._sr = sr
        self.recognizer = sr.Recognizer()
        try:
            self.mic = sr.Microphone()
        except Exception as e:
            raise AudioError("no microphone available") from e

    def listen(self, timeout=10, phrase_limit=15):
        with self.mic as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            try:
                return self.recognizer.listen(
                    source, timeout=timeout, phrase_time_limit=phrase_limit)
            except Exception as e:
                raise AudioError("listening failed/timeout") from e


class VoiceActivityDetector:
    """Adaptive VAD + endpointing (V3). Energy-based, stdlib only.

    Tracks a noise floor from quiet frames; speech = energy well above it.
    Hangover keeps short pauses inside one utterance; endpoint fires after
    `silence_frames` of quiet following speech. Accuracy in real noise must
    be measured on hardware/microphone recordings — not claimed here.
    """

    def __init__(self, ratio=3.0, hangover_frames=5, silence_frames=8,
                 min_floor=0.005):
        if ratio <= 0 or hangover_frames < 0 or silence_frames < 1 \
                or min_floor < 0:
            raise ValueError("invalid VAD parameters")
        self.ratio, self.hangover_frames = ratio, hangover_frames
        self.silence_frames, self.min_floor = silence_frames, min_floor
        self.noise_floor = min_floor
        self.in_speech = False
        self._hangover = 0
        self._silence = 0
        self.segments = 0

    def process(self, samples):
        """Return dict(active, started, ended) for one frame."""
        energy = frame_energy(samples)
        threshold = max(self.min_floor, self.noise_floor * self.ratio)
        loud = energy >= threshold
        started = ended = False
        if loud:
            if not self.in_speech:
                self.in_speech, started = True, True
                self.segments += 1
            self._hangover = self.hangover_frames
            self._silence = 0
        else:
            # adapt floor only on quiet frames, slowly
            self.noise_floor = 0.95 * self.noise_floor + 0.05 * max(
                energy, self.min_floor)
            if self.in_speech:
                if self._hangover > 0:
                    self._hangover -= 1
                else:
                    self._silence += 1
                    if self._silence >= self.silence_frames:
                        self.in_speech, ended = False, True
                        self._silence = 0
        return {"active": self.in_speech, "started": started, "ended": ended,
                "energy": round(energy, 4),
                "noise_floor": round(self.noise_floor, 4)}


def noise_gate(samples, floor=0.01, attenuation=0.1):
    """Simple noise reduction: attenuate samples below the noise floor and
    remove DC offset (rumble). Not a substitute for spectral denoise on DSP."""
    if not samples:
        return []
    attenuation = max(0.0, min(1.0, attenuation))
    dc = sum(samples) / len(samples)
    return [(s - dc) if abs(s - dc) >= floor else (s - dc) * attenuation
            for s in samples]
