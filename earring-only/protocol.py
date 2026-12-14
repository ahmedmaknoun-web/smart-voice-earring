"""Shared Beru earring BLE protocol. Firmware code only, no app code.

Ear ruby 8mm: speaker + BLE + battery (service 0xBE00).
Lip stud outside mouth: MEMS microphone only (service 0xBE10).
Phone/computer is only a BLE peer: wake word "beru", stop word "end",
voiceprint, AI answer, TTS audio back to the ear.
Prototype note: product needs 128-bit UUIDs + bonding/encryption.
"""
from enum import IntEnum

EAR_SERVICE_UUID = 0xBE00
EAR_AUDIO_IN_UUID = 0xBE01
EAR_BATTERY_UUID = 0xBE02
EAR_CONTROL_UUID = 0xBE03
EAR_STATUS_UUID = 0xBE04

LIP_SERVICE_UUID = 0xBE10
LIP_AUDIO_OUT_UUID = 0xBE11
LIP_BATTERY_UUID = 0xBE12
LIP_CONTROL_UUID = 0xBE13
LIP_STATUS_UUID = 0xBE14

EAR_NAME = "Beru-Ear"
LIP_NAME = "Beru-LipMic"
SAMPLE_RATE_HZ = 16000
AUDIO_PAYLOAD_MAX = 180
FLAG_START = 0x01
FLAG_END = 0x02
FLAG_VOICE_ACTIVE = 0x04
LOW_BATTERY_PERCENT = 15
STATUS_CHARGING = 0x01
STATUS_LOW_BATTERY = 0x02
BATTERY_REPORT_SECONDS = 30

class State(IntEnum):
    IDLE = 0       # waiting for wake word
    LISTENING = 1  # capturing question
    ANSWERING = 2  # ear plays answer, lip mic muted
    OFF = 3        # stop word / off

def encode_audio(sequence, flags, pcm):
    pcm = bytes(pcm)
    if len(pcm) > AUDIO_PAYLOAD_MAX:
        raise ValueError("payload too large")
    return bytes([sequence & 0xFF, flags & 0xFF]) + pcm

def decode_audio(packet):
    packet = bytes(packet)
    if len(packet) < 2:
        raise ValueError("packet too short")
    return packet[0], packet[1], packet[2:]

def encode_control(state, volume=70):
    return bytes([int(State(state)), max(0, min(100, int(volume)))])

def decode_control(data):
    data = bytes(data)
    if len(data) != 2:
        raise ValueError("control must be 2 bytes")
    return State(data[0]), data[1]

def encode_status(state, battery_percent, charging=False):
    battery_percent = max(0, min(100, int(battery_percent)))
    flags = (STATUS_CHARGING if charging else 0)
    if battery_percent < LOW_BATTERY_PERCENT:
        flags |= STATUS_LOW_BATTERY
    return bytes([int(State(state)), battery_percent, flags])

def decode_status(data):
    data = bytes(data)
    if len(data) != 3:
        raise ValueError("status must be 3 bytes")
    return {"state": State(data[0]), "battery_percent": data[1],
            "charging": bool(data[2] & STATUS_CHARGING),
            "low_battery": bool(data[2] & STATUS_LOW_BATTERY)}
