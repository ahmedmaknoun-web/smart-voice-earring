"""Beru lip stud microphone - CircuitPython-style firmware (Python version).

Role: external lip stud (outside the mouth) holding only a MEMS
microphone. Streams voice packets to the phone by BLE; the phone
checks wake word "beru" + voiceprint and answers via the ear ruby.

Honest hardware notes:
- Starting point, UNTESTED on hardware. Needs a CircuitPython BLE
  board (e.g. nRF52840) with a PDM MEMS microphone.
- IDLE streams only voice-active packets (energy VAD) to save the
  tiny battery; LISTENING streams all; muted while ANSWERING so it
  does not hear its own answer. VAD threshold needs tuning.
- Imports are guarded so this file compiles/checks on a computer;
  on the board, copy beru_protocol.py next to it as code.py support.
"""

import time

try:
    import board
    import audiobusio
    import analogio
    from adafruit_ble import BLERadio
    from adafruit_ble.advertising.standard import ProvideServicesAdvertisement
    from adafruit_ble.services import Service
    from adafruit_ble.characteristics import Characteristic
    from adafruit_ble.uuid import VendorUUID
    ON_HARDWARE = True
except ImportError:
    ON_HARDWARE = False

from beru_protocol import (
    FLAG_END_OF_UTTERANCE, FLAG_START_OF_UTTERANCE, FLAG_VOICE_ACTIVE,
    LIP_ADVERTISED_NAME, LIP_AUDIO_OUT_UUID, LIP_BATTERY_UUID,
    LIP_CONTROL_UUID, LIP_SERVICE_UUID, LIP_STATUS_UUID,
    BeruState, decode_control, encode_audio_packet, encode_status,
)

MIC_CLOCK_PIN_NAME = "D1"  # PDM clock
MIC_DATA_PIN_NAME = "D2"   # PDM data
BATTERY_PIN_NAME = "A1"
VAD_ENERGY_THRESHOLD = 0.02  # tune on hardware


def frame_energy(samples):
    if not samples:
        return 0.0
    return sum(abs(s) for s in samples) / len(samples) / 32768.0


def to_8bit(samples):
    """16-bit signed samples -> 8-bit unsigned PCM bytes."""
    return bytes(max(0, min(255, (s >> 8) + 128)) for s in samples)


def battery_percent(raw_adc):
    volts = raw_adc / 65535.0 * 3.3 * 2
    percent = (volts - 3.3) / (4.2 - 3.3) * 100
    return max(0, min(100, int(percent)))


def main():
    if not ON_HARDWARE:
        print("Lip mic firmware: run on CircuitPython BLE hardware.")
        print("Advertises as", LIP_ADVERTISED_NAME,
              "service", hex(LIP_SERVICE_UUID))
        return

    mic = audiobusio.PDMIn(getattr(board, MIC_CLOCK_PIN_NAME),
                           getattr(board, MIC_DATA_PIN_NAME),
                           sample_rate=16000, bit_depth=16)
    battery_adc = analogio.AnalogIn(getattr(board, BATTERY_PIN_NAME))
    state = BeruState.IDLE
    sequence = 0
    was_active = False

    radio = BLERadio()
    radio.name = LIP_ADVERTISED_NAME

    class LipService(Service):
        uuid = VendorUUID(LIP_SERVICE_UUID)
        audio_out = Characteristic(uuid=VendorUUID(LIP_AUDIO_OUT_UUID),
                                   properties=Characteristic.NOTIFY)
        battery = Characteristic(uuid=VendorUUID(LIP_BATTERY_UUID),
                                 properties=Characteristic.READ |
                                 Characteristic.NOTIFY)
        control = Characteristic(uuid=VendorUUID(LIP_CONTROL_UUID),
                                 properties=Characteristic.WRITE)
        status = Characteristic(uuid=VendorUUID(LIP_STATUS_UUID),
                                properties=Characteristic.READ |
                                Characteristic.NOTIFY)

    service = LipService()
    advertisement = ProvideServicesAdvertisement(service)
    buffer = bytearray(360)  # 180 samples of 16-bit audio
    last_battery_report = 0

    while True:
        radio.start_advertising(advertisement)
        while not radio.connected:
            time.sleep(0.1)
        radio.stop_advertising()
        while radio.connected:
            if service.control.value:
                state, _volume = decode_control(service.control.value)
                service.control.value = b""
            if state in (BeruState.IDLE, BeruState.LISTENING):
                mic.record(buffer, len(buffer))
                samples = [int.from_bytes(buffer[i:i + 2], "little",
                                          signed=True)
                           for i in range(0, len(buffer), 2)]
                active = frame_energy(samples) >= VAD_ENERGY_THRESHOLD
                if state == BeruState.LISTENING or active or was_active:
                    flags = FLAG_VOICE_ACTIVE if active else 0
                    if active and not was_active:
                        flags |= FLAG_START_OF_UTTERANCE
                    if was_active and not active:
                        flags |= FLAG_END_OF_UTTERANCE
                    service.audio_out.value = encode_audio_packet(
                        sequence, flags, to_8bit(samples))
                    sequence = (sequence + 1) & 0xFF
                was_active = active
            now = time.monotonic()
            if now - last_battery_report >= 30:
                last_battery_report = now
                percent = battery_percent(battery_adc.value)
                service.battery.value = bytes([percent])
                service.status.value = encode_status(state, percent)
            time.sleep(0.005)


if __name__ == "__main__":
    main()
