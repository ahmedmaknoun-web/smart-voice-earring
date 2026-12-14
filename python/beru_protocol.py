"""Shared Beru BLE protocol constants and packet helpers (Python version).

Mirrors earring/beru-protocol.h and earring/PROTOCOL.md exactly, so the
Python phone brain, the Arduino sketches, and the CircuitPython sketches
all agree on UUIDs, packet format, and states.

Voice only. No camera. The phone/computer is the brain: wake word
"beru" / "بيرو", stop word "end", voiceprint check, answers.
"""

from enum import IntEnum

# ---- BLE services -----------------------------------------------------------
# Ear ruby (speaker):    service 0xBE00
# Lip mic  (microphone): service 0xBE10
# Short 16-bit UUIDs are a prototype shortcut. A product must use full
# 128-bit UUIDs with BLE bonding + encryption: voice audio is private.
EAR_SERVICE_UUID = 0xBE00
EAR_AUDIO_IN_UUID = 0xBE01   # write w/o resp: phone -> ear (TTS PCM)
EAR_BATTERY_UUID = 0xBE02    # read + notify:  uint8 percent 0..100
EAR_CONTROL_UUID = 0xBE03    # write:          phone -> ear (control)
EAR_STATUS_UUID = 0xBE04     # read + notify:  status

LIP_SERVICE_UUID = 0xBE10
LIP_AUDIO_OUT_UUID = 0xBE11  # notify:         lip -> phone (mic PCM)
LIP_BATTERY_UUID = 0xBE12    # read + notify:  uint8 percent 0..100
LIP_CONTROL_UUID = 0xBE13    # write:          phone -> lip (control)
LIP_STATUS_UUID = 0xBE14     # read + notify:  status

EAR_ADVERTISED_NAME = "Beru-Ear"
LIP_ADVERTISED_NAME = "Beru-LipMic"

# ---- Audio format -----------------------------------------------------------
# Mono PCM, 16 kHz, 8-bit unsigned on the wire. Raw PCM is a prototype
# shortcut; a product should use a speech codec (LC3 / Opus).
SAMPLE_RATE_HZ = 16000
AUDIO_PAYLOAD_MAX = 180      # bytes of PCM per packet (fits MTU 247)
AUDIO_HEADER_BYTES = 2       # sequence byte + flags byte

FLAG_START_OF_UTTERANCE = 0x01
FLAG_END_OF_UTTERANCE = 0x02
FLAG_VOICE_ACTIVE = 0x04

# ---- Battery / advertising --------------------------------------------------
BATTERY_REPORT_SECONDS = 30
LOW_BATTERY_PERCENT = 15
STATUS_CHARGING = 0x01
STATUS_LOW_BATTERY = 0x02
ADV_FAST_INTERVAL_MS = 20
ADV_SLOW_INTERVAL_MS = 1000
ADV_FAST_TIMEOUT_SECONDS = 30


class BeruState(IntEnum):
    """States owned by the phone, mirrored on both devices."""

    IDLE = 0       # waiting for wake word "beru" / "بيرو"
    LISTENING = 1  # wake word heard (+ voiceprint), capturing the question
    ANSWERING = 2  # phone speaking the answer into the ear ruby
    OFF = 3        # stop word "end" heard / user turned it off


WAKE_WORDS = ("beru", "بيرو")
STOP_WORDS = ("end",)


def is_wake_word(text):
    """True if the transcript contains a wake word."""
    low = (text or "").strip().lower()
    return any(word in low for word in WAKE_WORDS)


def is_stop_word(text):
    """True if the transcript is/contains the stop word."""
    low = (text or "").strip().lower()
    return any(word == low or word in low.split() for word in STOP_WORDS)


def encode_audio_packet(sequence, flags, pcm):
    """Build one audio packet: [sequence, flags, *pcm]."""
    pcm = bytes(pcm)
    if len(pcm) > AUDIO_PAYLOAD_MAX:
        raise ValueError("PCM payload exceeds %d bytes" % AUDIO_PAYLOAD_MAX)
    return bytes([sequence & 0xFF, flags & 0xFF]) + pcm


def decode_audio_packet(packet):
    """Split one audio packet into (sequence, flags, pcm)."""
    packet = bytes(packet)
    if len(packet) < AUDIO_HEADER_BYTES:
        raise ValueError("packet shorter than %d-byte header" % AUDIO_HEADER_BYTES)
    return packet[0], packet[1], packet[AUDIO_HEADER_BYTES:]


def encode_control(state, volume=70):
    """BeruControl: 2 bytes [state, volume 0..100] (volume: ear only)."""
    return bytes([int(BeruState(state)), max(0, min(100, int(volume)))])


def decode_control(data):
    data = bytes(data)
    if len(data) != 2:
        raise ValueError("control packet must be 2 bytes")
    return BeruState(data[0]), data[1]


def encode_status(state, battery_percent, charging=False):
    """BeruStatus: 3 bytes [state, battery %, flags]."""
    battery_percent = max(0, min(100, int(battery_percent)))
    flags = 0
    if charging:
        flags |= STATUS_CHARGING
    if battery_percent < LOW_BATTERY_PERCENT:
        flags |= STATUS_LOW_BATTERY
    return bytes([int(BeruState(state)), battery_percent, flags])


def decode_status(data):
    data = bytes(data)
    if len(data) != 3:
        raise ValueError("status packet must be 3 bytes")
    return {
        "state": BeruState(data[0]),
        "battery_percent": data[1],
        "charging": bool(data[2] & STATUS_CHARGING),
        "low_battery": bool(data[2] & STATUS_LOW_BATTERY),
    }
