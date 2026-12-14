"""Stdlib unittest for Beru protocol packets + wake/end state logic.

Run: python3 -m unittest test_beru -v
"""

import unittest

from beru_phone import BeruBrain, answer, voiceprint_matches
from beru_protocol import (
    AUDIO_PAYLOAD_MAX, FLAG_START_OF_UTTERANCE, FLAG_VOICE_ACTIVE,
    BeruState, decode_audio_packet, decode_control, decode_status,
    encode_audio_packet, encode_control, encode_status,
    is_stop_word, is_wake_word,
)


class ProtocolTest(unittest.TestCase):
    def test_audio_packet_roundtrip(self):
        packet = encode_audio_packet(
            7, FLAG_START_OF_UTTERANCE | FLAG_VOICE_ACTIVE, b"\x80\x81\x82")
        self.assertEqual(packet[:2], bytes([7, 0x05]))
        seq, flags, pcm = decode_audio_packet(packet)
        self.assertEqual((seq, flags, pcm), (7, 0x05, b"\x80\x81\x82"))

    def test_audio_packet_sequence_wraps_and_size_limit(self):
        self.assertEqual(encode_audio_packet(256, 0, b"")[0], 0)
        with self.assertRaises(ValueError):
            encode_audio_packet(0, 0, b"x" * (AUDIO_PAYLOAD_MAX + 1))
        with self.assertRaises(ValueError):
            decode_audio_packet(b"\x01")

    def test_control_and_status_roundtrip(self):
        state, volume = decode_control(encode_control(BeruState.LISTENING, 80))
        self.assertEqual((state, volume), (BeruState.LISTENING, 80))
        status = decode_status(encode_status(BeruState.IDLE, 10, charging=True))
        self.assertEqual(status["state"], BeruState.IDLE)
        self.assertEqual(status["battery_percent"], 10)
        self.assertTrue(status["charging"])
        self.assertTrue(status["low_battery"])  # below 15%


class WakeEndTest(unittest.TestCase):
    def test_wake_and_stop_words(self):
        self.assertTrue(is_wake_word("beru"))
        self.assertTrue(is_wake_word("بيرو"))
        self.assertFalse(is_wake_word("hello"))
        self.assertTrue(is_stop_word("end"))
        self.assertFalse(is_stop_word("hello"))

    def test_state_flow(self):
        brain = BeruBrain()
        self.assertIsNone(brain.handle("hello"))  # ignored before wake
        self.assertEqual(brain.state, BeruState.IDLE)
        self.assertIsNotNone(brain.handle("beru"))
        self.assertEqual(brain.state, BeruState.LISTENING)
        self.assertIsNotNone(brain.handle("hello"))
        self.assertEqual(brain.state, BeruState.IDLE)  # answered, back to idle
        self.assertIsNotNone(brain.handle("end"))
        self.assertEqual(brain.state, BeruState.OFF)
        self.assertIsNotNone(brain.handle("بيرو"))  # wakes again
        self.assertEqual(brain.state, BeruState.LISTENING)

    def test_voiceprint_gate(self):
        enrolled = {"pitch_hz": 120.0, "energy": 0.1}
        self.assertTrue(voiceprint_matches({"pitch_hz": 130.0}, enrolled))
        self.assertFalse(voiceprint_matches({"pitch_hz": 220.0}, enrolled))
        brain = BeruBrain(enrolled=enrolled)
        self.assertIsNone(brain.handle("beru", {"pitch_hz": 220.0}))
        self.assertEqual(brain.state, BeruState.IDLE)

    def test_answers(self):
        self.assertIn("هلو", answer("hello"))
        self.assertIn("beru", answer("who are you"))


if __name__ == "__main__":
    unittest.main()
