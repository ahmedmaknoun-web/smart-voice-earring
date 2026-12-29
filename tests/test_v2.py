"""Unit tests v2. Run: python3 -m unittest discover -s tests -v"""
import io
import json
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.ai import AIEngine, AIError
from app.assistant import Assistant
from app.audio import frame_energy, is_voice_active, samples_to_8bit_pcm
from app.config import Config
from app.device import DeviceError, SimulatedDevice, reconnect_delays
from app.protocol import (BeruState, SequenceTracker, decode_audio_packet,
                          decode_control, decode_status, encode_audio_packet,
                          encode_control, encode_status, is_stop_word,
                          is_wake_word)
from app.stt import SpeechToText, detect_language
from app.tts import TextToSpeech
from app.voiceprint import Voiceprint, pitch_energy_profile


class ProtocolTest(unittest.TestCase):
    def test_packet_roundtrip_and_crc(self):
        pkt = encode_audio_packet(70000, 0x05, b"\x80\x81")
        seq, flags, pcm = decode_audio_packet(pkt)
        self.assertEqual((seq, flags, pcm), (70000 & 0xFFFF, 0x05, b"\x80\x81"))
        bad = bytearray(pkt); bad[3] ^= 0xFF
        with self.assertRaises(ValueError):
            decode_audio_packet(bytes(bad))

    def test_sequence_loss_and_wrap(self):
        t = SequenceTracker()
        self.assertEqual(t.check(65534), 0)
        self.assertEqual(t.check(0), 1)      # 65535 lost across wrap
        self.assertEqual(t.check(1), 0)
        self.assertEqual(t.lost, 1)

    def test_control_status_battery(self):
        self.assertEqual(decode_control(encode_control(BeruState.LISTENING, 80)),
                         (BeruState.LISTENING, 80))
        s = decode_status(encode_status(BeruState.LISTENING, 10, True, True))
        self.assertTrue(s["low_battery"] and s["charging"] and s["mic_active"])

    def test_wake_stop_arabic_english(self):
        self.assertTrue(is_wake_word("بيرو"))
        self.assertTrue(is_wake_word("Beru please"))
        self.assertTrue(is_stop_word("end"))
        self.assertFalse(is_stop_word("ending"))


class AITest(unittest.TestCase):
    def test_offline_demo_labelled(self):
        engine = AIEngine(Config(ai_api_key=""))
        self.assertIn("تجريبي", engine.answer("شنو هذا؟"))

    def test_real_ai_request_shape_and_history(self):
        seen = {}

        class Resp:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self):
                return json.dumps({"choices": [{"message":
                    {"content": "جواب حقيقي"}}]}).encode()

        def opener(req, timeout):
            seen["url"] = req.full_url
            seen["auth"] = req.headers.get("Authorization")
            seen["body"] = json.loads(req.data.decode())
            return Resp()

        engine = AIEngine(Config(ai_api_key="test-key"), opener=opener)
        self.assertEqual(engine.answer("سؤال"), "جواب حقيقي")
        self.assertEqual(seen["auth"], "Bearer test-key")
        self.assertTrue(seen["url"].endswith("/chat/completions"))
        self.assertEqual(len(engine.history), 2)

    def test_ai_network_error_raises(self):
        def opener(req, timeout):
            raise OSError("offline")
        engine = AIEngine(Config(ai_api_key="k"), opener=opener)
        with self.assertRaises(AIError):
            engine.answer("hi")

    def test_config_from_env_no_hardcoded_key(self):
        os.environ["AI_API_KEY"] = "env-key"
        try:
            self.assertTrue(Config.from_env().ai_configured)
        finally:
            del os.environ["AI_API_KEY"]


class AssistantTest(unittest.TestCase):
    def make(self, **kw):
        printed = []
        assistant = Assistant(AIEngine(Config(ai_api_key="")),
                              tts=TextToSpeech(printer=lambda *a: printed.append(a)),
                              **kw)
        return assistant, printed

    def test_full_loop_arabic(self):
        a, _ = self.make()
        self.assertIsNone(a.handle_text("سلام"))          # before wake
        self.assertIsNotNone(a.handle_text("بيرو"))
        self.assertEqual(a.state, BeruState.LISTENING)
        self.assertTrue(a.mic_active)
        self.assertIsNotNone(a.handle_text("شنو الوقت؟"))
        self.assertEqual(a.state, BeruState.IDLE)
        self.assertFalse(a.mic_active)
        a.handle_text("end")
        self.assertEqual(a.state, BeruState.OFF)

    def test_ai_failure_does_not_crash(self):
        class Boom:
            config = Config(ai_api_key="k")
            def answer(self, q): raise AIError("down")
        a = Assistant(Boom(), tts=TextToSpeech(printer=lambda *x: None))
        a.handle_text("beru")
        reply = a.handle_text("question")
        self.assertIn("مشكل", reply)
        self.assertEqual(a.state, BeruState.IDLE)

    def test_voiceprint_gate_experimental(self):
        vp = Voiceprint.enroll([{"pitch_hz": 120.0, "energy": 0.1}])
        self.assertTrue(vp.profile["experimental"])
        a, _ = self.make(voiceprint=vp)
        self.assertIsNone(a.handle_text("beru", {"pitch_hz": 240.0}))
        self.assertIsNotNone(a.handle_text("beru", {"pitch_hz": 125.0}))


class DeviceTest(unittest.TestCase):
    def test_reconnect_backoff_and_battery(self):
        self.assertEqual(reconnect_delays(3, 1.0), [1.0, 2.0, 4.0])
        dev = SimulatedDevice(battery_percent=12, fail_connects=2)
        dev.connect_with_retry(max_attempts=5, base_delay_s=0.01,
                               sleep=lambda s: None)
        self.assertTrue(dev.connected)
        self.assertEqual(dev.connect_attempts, 3)
        self.assertTrue(dev.status()["low_battery"])

    def test_reconnect_gives_up(self):
        dev = SimulatedDevice(fail_connects=99)
        with self.assertRaises(DeviceError):
            dev.connect_with_retry(max_attempts=2, sleep=lambda s: None)

    def test_audio_packet_loss_counted(self):
        dev = SimulatedDevice(); dev.connect()
        dev.send_audio_packet(encode_audio_packet(0, 1, b"\x80"))
        lost = dev.send_audio_packet(encode_audio_packet(3, 2, b"\x80"))
        self.assertEqual(lost, 2)
        with self.assertRaises(ValueError):
            dev.send_audio_packet(b"\x00\x00\x00\x80\x00\x00")


class AudioSttTtsTest(unittest.TestCase):
    def test_vad_and_pcm(self):
        loud = [0.5 * math.sin(i) for i in range(160)]
        self.assertTrue(is_voice_active(loud))
        self.assertFalse(is_voice_active([0.0] * 160))
        self.assertGreater(frame_energy(loud), 0)
        self.assertEqual(len(samples_to_8bit_pcm(loud)), 160)

    def test_language_detect_and_text_stt(self):
        self.assertEqual(detect_language("شنو الوقت"), "ar")
        self.assertEqual(detect_language("what time"), "en")
        self.assertEqual(SpeechToText.transcribe_text(" hello "), ("hello", "en"))

    def test_stt_fallback_language(self):
        class Rec:
            def recognize_google(self, audio, language):
                if language == "ar-TN":
                    raise Exception("unknown")
                return "hello beru"
        stt = SpeechToText(Config(stt_language="auto"), recognizer=Rec())
        self.assertEqual(stt.transcribe_audio(object()), ("hello beru", "en-US"))

    def test_pitch_profile(self):
        samples = [0.5 * math.sin(2 * math.pi * 120 * i / 16000)
                   for i in range(4000)]
        profile = pitch_energy_profile(samples)
        self.assertAlmostEqual(profile["pitch_hz"], 120, delta=15)


if __name__ == "__main__":
    unittest.main()
