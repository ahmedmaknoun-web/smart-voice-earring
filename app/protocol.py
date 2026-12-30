"""BLE protocol v2: 128-bit UUIDs, sequence numbers, CRC-16 integrity.

Packet: [seq u16 LE][flags u8][payload ...][crc16 u16 LE]
CRC covers seq+flags+payload. Audio payload max 180 bytes (MTU 247).
"""
import re
from enum import IntEnum

# 128-bit vendor UUIDs (prototype namespace; register before product use)
EAR_SERVICE_UUID = "be000001-1a2b-4c3d-8e5f-000000000001"
EAR_AUDIO_IN_UUID = "be000002-1a2b-4c3d-8e5f-000000000001"   # write-no-rsp phone->ear
EAR_BATTERY_UUID = "be000003-1a2b-4c3d-8e5f-000000000001"    # read+notify uint8 %
EAR_CONTROL_UUID = "be000004-1a2b-4c3d-8e5f-000000000001"    # write phone->ear
EAR_STATUS_UUID = "be000005-1a2b-4c3d-8e5f-000000000001"     # read+notify

LIP_SERVICE_UUID = "be000011-1a2b-4c3d-8e5f-000000000001"
LIP_AUDIO_OUT_UUID = "be000012-1a2b-4c3d-8e5f-000000000001"  # notify lip->phone
LIP_BATTERY_UUID = "be000013-1a2b-4c3d-8e5f-000000000001"    # read+notify uint8 %
LIP_CONTROL_UUID = "be000014-1a2b-4c3d-8e5f-000000000001"    # write phone->lip
LIP_STATUS_UUID = "be000015-1a2b-4c3d-8e5f-000000000001"     # read+notify

# Standard Battery Service (also expose for OS integration)
BATTERY_SERVICE_UUID = "0000180f-0000-1000-8000-00805f9b34fb"
BATTERY_LEVEL_UUID = "00002a19-0000-1000-8000-00805f9b34fb"

SAMPLE_RATE_HZ = 16000
AUDIO_PAYLOAD_MAX = 180
HEADER_BYTES = 3
CRC_BYTES = 2
FLAG_START = 0x01
FLAG_END = 0x02
FLAG_VOICE_ACTIVE = 0x04
LOW_BATTERY_PERCENT = 15
STATUS_CHARGING = 0x01
STATUS_LOW_BATTERY = 0x02
STATUS_MIC_ACTIVE = 0x04


class BeruState(IntEnum):
    IDLE = 0
    LISTENING = 1
    ANSWERING = 2
    OFF = 3
    ERROR = 4


WAKE_WORDS = ("beru", "بيرو", "بيروو")
STOP_WORDS = ("end", "إنهاء", "توقف")


_TOKEN_RE = re.compile(r"[^\s,.!?؟،;:()\[\]{}\"'«»]+")
_ARABIC_MARKS = re.compile(r"[\u064b-\u0652\u0640]")


def tokenize(text):
    """Lowercase word tokens, punctuation stripped, Arabic vowel marks
    and tatweel removed so "بِيرُو" and "beru," match their plain forms."""
    cleaned = _ARABIC_MARKS.sub("", (text or "").strip().lower())
    return _TOKEN_RE.findall(cleaned)


def is_wake_word(text):
    """Token-exact: "beru," wakes, "berube" does not."""
    return any(t in WAKE_WORDS for t in tokenize(text))


def is_stop_word(text):
    """True only when the whole utterance is the stop word ("end.").
    A question that merely contains "end" must not switch the device off."""
    tokens = tokenize(text)
    return len(tokens) == 1 and tokens[0] in STOP_WORDS


def crc16(data, poly=0xA001, init=0xFFFF):
    crc = init
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ poly if crc & 1 else crc >> 1
    return crc & 0xFFFF


def encode_audio_packet(sequence, flags, pcm):
    pcm = bytes(pcm)
    if len(pcm) > AUDIO_PAYLOAD_MAX:
        raise ValueError("PCM payload exceeds %d bytes" % AUDIO_PAYLOAD_MAX)
    seq = int(sequence) & 0xFFFF
    body = bytes([seq & 0xFF, seq >> 8, flags & 0xFF]) + pcm
    crc = crc16(body)
    return body + bytes([crc & 0xFF, crc >> 8])


def decode_audio_packet(packet):
    packet = bytes(packet)
    if len(packet) < HEADER_BYTES + CRC_BYTES:
        raise ValueError("packet too short")
    body, crc_bytes = packet[:-CRC_BYTES], packet[-CRC_BYTES:]
    expected = crc_bytes[0] | (crc_bytes[1] << 8)
    if crc16(body) != expected:
        raise ValueError("CRC mismatch: corrupted packet")
    seq = body[0] | (body[1] << 8)
    return seq, body[2], body[HEADER_BYTES:]


class SequenceTracker:
    """Detects lost / out-of-order packets (16-bit wrap aware)."""

    def __init__(self):
        self.last = None
        self.lost = 0
        self.received = 0

    def check(self, seq):
        seq &= 0xFFFF
        self.received += 1
        if self.last is None:
            self.last = seq
            return 0
        gap = (seq - self.last - 1) & 0xFFFF
        if gap >= 0x8000:     # out-of-order / duplicate, not a huge loss
            return 0
        self.lost += gap
        self.last = seq
        return gap


def encode_control(state, volume=70):
    return bytes([int(BeruState(state)), max(0, min(100, int(volume)))])


def decode_control(data):
    data = bytes(data)
    if len(data) != 2:
        raise ValueError("control packet must be 2 bytes")
    if data[1] > 100:
        raise ValueError("volume out of range 0-100")
    return BeruState(data[0]), data[1]


def encode_status(state, battery_percent, charging=False, mic_active=False):
    battery_percent = max(0, min(100, int(battery_percent)))
    flags = 0
    if charging:
        flags |= STATUS_CHARGING
    if battery_percent < LOW_BATTERY_PERCENT:
        flags |= STATUS_LOW_BATTERY
    if mic_active:
        flags |= STATUS_MIC_ACTIVE
    return bytes([int(BeruState(state)), battery_percent, flags])


def decode_status(data):
    data = bytes(data)
    if len(data) != 3:
        raise ValueError("status packet must be 3 bytes")
    if data[1] > 100:
        raise ValueError("battery percent out of range 0-100")
    return {"state": BeruState(data[0]), "battery_percent": data[1],
            "charging": bool(data[2] & STATUS_CHARGING),
            "low_battery": bool(data[2] & STATUS_LOW_BATTERY),
            "mic_active": bool(data[2] & STATUS_MIC_ACTIVE)}


def battery_percent_from_voltage(volts, v_min=3.3, v_max=4.2):
    """Rough LiPo estimate. Must be calibrated on real hardware."""
    if v_max <= v_min:
        raise ValueError("v_max must be greater than v_min")
    return max(0, min(100, int((volts - v_min) / (v_max - v_min) * 100)))
