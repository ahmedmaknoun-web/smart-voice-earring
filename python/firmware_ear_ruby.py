"""Beru ear ruby 8mm - CircuitPython-style firmware (Python version).

Role: BLE receiver + bone-conduction speaker + battery monitor.
The phone is the brain (see beru_phone.py); the ruby only speaks.

Honest hardware notes:
- Starting point, UNTESTED on hardware. Needs a CircuitPython board
  with BLE (e.g. nRF52840) plus a bone-conduction transducer + amp.
- Real 8mm needs a custom PCB and tiny 20-30 mAh cell: 1-2 hours.
- Pins, amp gain, and battery curve need bring-up tuning.
- Imports are guarded so this file compiles/checks on a computer;
  on the board, copy beru_protocol.py next to it as code.py support.
"""

import time

try:
    import board
    import analogio
    import pwmio
    from adafruit_ble import BLERadio
    from adafruit_ble.advertising.standard import ProvideServicesAdvertisement
    from adafruit_ble.services import Service
    from adafruit_ble.characteristics import Characteristic
    from adafruit_ble.uuid import VendorUUID
    ON_HARDWARE = True
except ImportError:
    ON_HARDWARE = False

from beru_protocol import (
    EAR_ADVERTISED_NAME, EAR_AUDIO_IN_UUID, EAR_BATTERY_UUID,
    EAR_CONTROL_UUID, EAR_SERVICE_UUID, EAR_STATUS_UUID,
    BeruState, decode_audio_packet, decode_control, encode_status,
)

SPEAKER_PIN_NAME = "A0"   # bone-conduction transducer driver (via amp)
BATTERY_PIN_NAME = "A1"   # battery voltage divider
SAMPLE_PERIOD_S = 1.0 / 16000


def battery_percent(raw_adc):
    """Rough LiPo percent from a 0..65535 ADC reading. Tune on hardware."""
    volts = raw_adc / 65535.0 * 3.3 * 2  # divider assumed 1:1
    percent = (volts - 3.3) / (4.2 - 3.3) * 100
    return max(0, min(100, int(percent)))


def main():
    if not ON_HARDWARE:
        print("Ear ruby firmware: run on CircuitPython BLE hardware.")
        print("Advertises as", EAR_ADVERTISED_NAME,
              "service", hex(EAR_SERVICE_UUID))
        return

    speaker = pwmio.PWMOut(getattr(board, SPEAKER_PIN_NAME),
                           frequency=16000, duty_cycle=0)
    battery_adc = analogio.AnalogIn(getattr(board, BATTERY_PIN_NAME))
    state = BeruState.IDLE
    volume = 70

    radio = BLERadio()
    radio.name = EAR_ADVERTISED_NAME

    class EarService(Service):
        uuid = VendorUUID(EAR_SERVICE_UUID)
        audio_in = Characteristic(uuid=VendorUUID(EAR_AUDIO_IN_UUID),
                                  properties=Characteristic.WRITE_NO_RESPONSE)
        battery = Characteristic(uuid=VendorUUID(EAR_BATTERY_UUID),
                                 properties=Characteristic.READ |
                                 Characteristic.NOTIFY)
        control = Characteristic(uuid=VendorUUID(EAR_CONTROL_UUID),
                                 properties=Characteristic.WRITE)
        status = Characteristic(uuid=VendorUUID(EAR_STATUS_UUID),
                                properties=Characteristic.READ |
                                Characteristic.NOTIFY)

    service = EarService()
    advertisement = ProvideServicesAdvertisement(service)
    last_battery_report = 0

    while True:
        radio.start_advertising(advertisement)
        while not radio.connected:
            time.sleep(0.1)
        radio.stop_advertising()
        while radio.connected:
            if service.control.value:
                state, volume = decode_control(service.control.value)
                service.control.value = b""
            if service.audio_in.value:
                packet = service.audio_in.value
                service.audio_in.value = b""
                if state == BeruState.ANSWERING:
                    _seq, _flags, pcm = decode_audio_packet(packet)
                    for sample in pcm:  # 8-bit unsigned PCM -> PWM duty
                        speaker.duty_cycle = int(sample / 255 * 65535
                                                 * volume / 100)
                        time.sleep(SAMPLE_PERIOD_S)
                    speaker.duty_cycle = 0
            now = time.monotonic()
            if now - last_battery_report >= 30:
                last_battery_report = now
                percent = battery_percent(battery_adc.value)
                service.battery.value = bytes([percent])
                service.status.value = encode_status(state, percent)
            time.sleep(0.01)


if __name__ == "__main__":
    main()
