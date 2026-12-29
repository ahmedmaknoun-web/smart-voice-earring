import asyncio, json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.ai import AIEngine, AIError, UsageGuard
from app.assistant import Assistant
from app.audio import VoiceActivityDetector, noise_gate
from app.battery import BatteryManager
from app.bluetooth_manager import (BluetoothManager, SimulatedTransport,
                                   evaluate_audio_path)
from app.config import Config
from app.conversation import ConversationManager
from app.device import SimulatedDevice
from app.protocol import BeruState
from app.security import PairingRegistry, PrivacySettings, redact
from app.wake_word import WakeWordDetector


def cfg(**kw):
    c = Config(ai_api_key="")
    for k, v in kw.items():
        setattr(c, k, v)
    return c


class TestV3(unittest.TestCase):
    def test_async_assistant_with_bt_manager(self):
        async def go():
            sim = SimulatedDevice(fail_connects=1)
            mgr = BluetoothManager(SimulatedTransport(sim), base_delay_s=0,
                                   sleep=lambda d: asyncio.sleep(0))
            await mgr.connect()          # retry after 1 failure
            self.assertEqual(mgr.state, "connected")
            self.assertEqual(await mgr.battery(), 87)
            a = Assistant(AIEngine(cfg()), device=mgr,
                          wake=WakeWordDetector(cooldown_s=0))
            self.assertIsNone(await a.handle_text_async("hello"))
            self.assertIn("نسمعك", await a.handle_text_async("beru"))
            self.assertTrue(a.mic_active)
            self.assertIn("الوقت", await a.handle_text_async("شنو الوقت؟"))
            self.assertEqual(a.state, BeruState.IDLE)
            await mgr.disconnect()
            self.assertEqual(mgr.state, "disconnected")
        asyncio.run(go())

    def test_discovery_simulated(self):
        async def go():
            mgr = BluetoothManager(SimulatedTransport())
            found = await mgr.discover()
            self.assertEqual({d["name"] for d in found},
                             {"Beru-Ear", "Beru-LipMic"})
        asyncio.run(go())

    def test_audio_path_evaluation(self):
        r = evaluate_audio_path()
        self.assertEqual(r["custom_gatt_payload_kbps"], 128)
        self.assertFalse(r["verified_on_hardware"])
        self.assertIn("LC3", r["recommendation"])

    def test_vad_endpoint(self):
        v = VoiceActivityDetector(hangover_frames=1, silence_frames=2)
        self.assertFalse(v.process([0.001] * 160)["active"])
        self.assertTrue(v.process([0.5] * 160)["started"])
        ended = [v.process([0.001] * 160)["ended"] for _ in range(5)]
        self.assertIn(True, ended)
        self.assertEqual(v.segments, 1)

    def test_noise_gate(self):
        out = noise_gate([0.5, -0.5, 0.001, -0.001], floor=0.05)
        self.assertAlmostEqual(out[0], 0.5, places=2)
        self.assertLess(abs(out[2]), 0.001)

    def test_wake_token_exact_and_cooldown(self):
        t = [100.0]
        w = WakeWordDetector(cooldown_s=2, clock=lambda: t[0])
        self.assertFalse(w.detect("berube is a word"))   # no substring fire
        self.assertTrue(w.detect("Beru, wake up"))
        self.assertFalse(w.detect("beru"))               # cooldown
        t[0] += 3
        self.assertTrue(w.detect("بيرو"))
        w.enabled = False; t[0] += 3
        self.assertFalse(w.detect("beru"))
        w.push_to_talk = True
        self.assertTrue(w.detect("anything"))

    def test_conversation_bounded_and_clear(self):
        c = ConversationManager(max_turns=2)
        for i in range(6):
            c.add("user", str(i))
        self.assertEqual(len(c.turns), 4)
        self.assertEqual(c.clear(), 4)

    def test_usage_guard(self):
        g = UsageGuard(request_limit=1, token_limit=10)
        g.check(); g.record(5)
        with self.assertRaises(AIError):
            g.check()

    def test_ai_provider_switch_and_context(self):
        e = AIEngine(cfg(ai_provider="offline"))
        self.assertEqual(e.provider, "offline")
        e.answer("hello")
        self.assertEqual(len(e.conversation.turns), 2)
        self.assertEqual(e.clear_context(), 2)

    def test_ai_cost_limit_blocks(self):
        c = cfg(ai_api_key="test-key", ai_daily_request_limit=0)
        e = AIEngine(c)
        with self.assertRaises(AIError):
            e.answer("hi")

    def test_private_mode_blocks(self):
        a = Assistant(AIEngine(cfg()), wake=WakeWordDetector(cooldown_s=0),
                      privacy=PrivacySettings(private_mode=True))
        self.assertIsNone(a.handle_text("beru"))
        self.assertFalse(a.mic_active)

    def test_security_helpers(self):
        self.assertNotIn("sk-secret123456", redact("key sk-secret123456 end"))
        r = PairingRegistry(); r.pair("Beru-Ear", "AA:BB")
        self.assertTrue(r.is_allowed("Beru-Ear", "AA:BB"))
        self.assertFalse(r.is_allowed("Beru-Ear", "CC:DD"))

    def test_battery_manager(self):
        b = BatteryManager()
        self.assertTrue(b.update("ear", 10)["low"])
        self.assertFalse(b.update("lip", 80)["low"])
        self.assertEqual(b.status()["low"], ["ear"])


if __name__ == "__main__":
    unittest.main()
