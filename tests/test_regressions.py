"""Regression tests for the V3 upgrade pass.

Each test pins a bug found while auditing the original V3 source:
substring wake matching, stop words inside questions, dropped
wake+question utterances, stale mic state in private mode, unwired
environment flags, usage-guard bypass on failed AI calls, bogus pitch
on silence, stale Bluetooth state, and fragile web-handler input.
Run: python3 -m unittest discover -s tests -v
"""
import asyncio
import http.client
import json
import os
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.ai import AIEngine, AIError
from app.assistant import Assistant
from app.bluetooth_manager import BluetoothManager, SimulatedTransport
from app.config import Config
from app.device import DeviceError, SimulatedDevice
from app.protocol import (BeruState, decode_control, decode_status,
                          is_stop_word, is_wake_word)
from app.security import PrivacySettings, redact
from app.voiceprint import Voiceprint, pitch_energy_profile
from app.wake_word import WakeWordDetector
from app.web_ui import make_handler


def make_assistant(**kw):
    kw.setdefault("wake", WakeWordDetector(cooldown_s=0))
    return Assistant(AIEngine(Config(ai_api_key="")), **kw)


class WakeStopTest(unittest.TestCase):
    def test_wake_is_token_exact_with_punctuation(self):
        self.assertTrue(is_wake_word("beru,"))
        self.assertTrue(is_wake_word("بِيرُو"))
        self.assertFalse(is_wake_word("berube is a word"))

    def test_stop_word_must_be_the_whole_utterance(self):
        self.assertTrue(is_stop_word("end."))
        self.assertTrue(is_stop_word("إنهاء"))
        self.assertFalse(is_stop_word("when does the film end"))

    def test_question_containing_end_is_answered_not_stopped(self):
        a = make_assistant()
        a.handle_text("beru")
        reply = a.handle_text("when does it end")
        self.assertIsNotNone(reply)
        self.assertEqual(a.state, BeruState.IDLE)

    def test_wake_and_question_in_one_utterance(self):
        a = make_assistant()
        reply = a.handle_text("beru, what time is it?")
        self.assertIn("It is", reply)
        self.assertEqual(a.state, BeruState.IDLE)
        self.assertFalse(a.mic_active)

    def test_push_to_talk_utterance_is_the_question(self):
        a = make_assistant(wake=WakeWordDetector(cooldown_s=0,
                                                 push_to_talk=True))
        self.assertIn("It is", a.handle_text("what time is it?"))


class PrivacyTest(unittest.TestCase):
    def test_private_mode_leaves_listening_and_clears_mic(self):
        a = make_assistant()
        a.handle_text("beru")
        self.assertTrue(a.mic_active)
        a.set_private_mode(True)
        self.assertEqual(a.state, BeruState.OFF)
        self.assertFalse(a.mic_active)
        self.assertIsNone(a.handle_text("beru"))
        a.set_private_mode(False)
        self.assertFalse(a.mic_active)          # never reopens by itself
        self.assertIsNotNone(a.handle_text("beru"))

    def test_redact_covers_key_assignments(self):
        self.assertNotIn("hunter2", redact("password=hunter2 ok"))
        self.assertNotIn("abc123", redact("AI_API_KEY: abc123"))


class ConfigTest(unittest.TestCase):
    def test_env_flags_parse_and_reject_garbage(self):
        with mock.patch.dict(os.environ, {"WAKE_ENABLED": "false",
                                          "KEEP_HISTORY": "0"}):
            cfg = Config.from_env()
        self.assertFalse(cfg.wake_enabled)
        self.assertFalse(cfg.keep_history)
        with mock.patch.dict(os.environ, {"AI_TIMEOUT_S": "abc"}):
            with self.assertRaises(ValueError):
                Config.from_env()
        with self.assertRaises(ValueError):
            Config(ai_timeout_s=0)


class AITest(unittest.TestCase):
    def test_failed_ai_call_still_counts_against_guard(self):
        def opener(req, timeout):
            raise OSError("offline")
        engine = AIEngine(Config(ai_api_key="test-key",
                                 ai_daily_request_limit=1),
                          opener=opener)
        with self.assertRaises(AIError):
            engine.answer("hi")
        with self.assertRaises(AIError) as ctx:
            engine.answer("hi again")
        self.assertIn("limit", str(ctx.exception))

    def test_unknown_provider_is_an_error_not_a_silent_fallback(self):
        engine = AIEngine(Config(ai_api_key="test-key",
                                 ai_provider="mystery"))
        with self.assertRaises(AIError):
            engine.answer("hi")

    def test_offline_demo_word_boundaries(self):
        engine = AIEngine(Config(ai_api_key=""))
        self.assertIn("Offline demo", engine.answer("this is a test"))


class ProtocolVoiceprintTest(unittest.TestCase):
    def test_out_of_range_packets_rejected(self):
        with self.assertRaises(ValueError):
            decode_control(bytes([1, 101]))
        with self.assertRaises(ValueError):
            decode_status(bytes([1, 101, 0]))

    def test_silence_has_no_pitch(self):
        self.assertEqual(pitch_energy_profile([0.0] * 4000)["pitch_hz"], 0.0)
        self.assertEqual(pitch_energy_profile([0.5] * 10)["pitch_hz"], 0.0)

    def test_corrupt_voiceprint_profile_is_ignored(self):
        self.assertIsNone(Voiceprint.load(__file__).profile)
        self.assertTrue(Voiceprint(["junk"]).matches({"pitch_hz": 120}))


class BluetoothTest(unittest.TestCase):
    def test_manager_state_matches_preconnected_transport(self):
        sim = SimulatedDevice()
        sim.connect()
        mgr = BluetoothManager(SimulatedTransport(sim))
        self.assertEqual(mgr.status()["bt_state"], "connected")

    def test_explicit_disconnect_is_not_undone_by_send_control(self):
        async def go():
            mgr = BluetoothManager(SimulatedTransport(),
                                   base_delay_s=0)
            await mgr.connect()
            await mgr.disconnect()
            with self.assertRaises(DeviceError):
                await mgr.send_control(BeruState.LISTENING)
            await mgr.connect()                 # explicit reconnect works
            self.assertEqual(mgr.state, "connected")
        asyncio.run(go())


class WebUiTest(unittest.TestCase):
    def setUp(self):
        self.assistant = make_assistant()
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(self.assistant))
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def request(self, method, path, body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port,
                                          timeout=5)
        payload = json.dumps(body) if body is not None else None
        conn.request(method, path, body=payload,
                     headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        data = resp.read()
        conn.close()
        return resp.status, data

    def test_chat_privacy_and_bad_input(self):
        status, data = self.request("POST", "/api/chat",
                                    {"text": "beru, what time is it?"})
        self.assertEqual(status, 200)
        self.assertIn("It is", json.loads(data)["reply"])
        status, _ = self.request("POST", "/api/chat", {"text": 42})
        self.assertEqual(status, 400)
        status, _ = self.request("POST", "/api/chat", ["not", "a", "dict"])
        self.assertEqual(status, 400)
        status, data = self.request("POST", "/api/privacy", {})
        self.assertTrue(json.loads(data)["private_mode"])
        status, data = self.request("GET", "/api/status?refresh=1")
        self.assertEqual(status, 200)
        self.assertFalse(json.loads(data)["mic_active"])


if __name__ == "__main__":
    unittest.main()
