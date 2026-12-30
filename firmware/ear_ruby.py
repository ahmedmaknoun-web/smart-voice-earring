"""Ear Ruby firmware sketch v3 (CircuitPython-style). UNTESTED ON HARDWARE.

First hardware prototype target: ~12 mm (not 8 mm). Reliability and
safety first: prove audio + BLE + battery at 12 mm, miniaturize later.
Needs: nRF52840 BLE board, speaker/bone-conduction transducer + amp,
LiPo + charger IC chosen/supervised by a qualified person.
Copy app/protocol.py constants here on the board (no package imports).
"""
try:
    import board  # noqa
    ON_HARDWARE = True
except ImportError:
    ON_HARDWARE = False

ADVERTISED_NAME = "Beru-Ear"
SERVICE_UUID = "be000001-1a2b-4c3d-8e5f-000000000001"
AUDIO_IN_UUID = "be000002-1a2b-4c3d-8e5f-000000000001"
BATTERY_UUID = "be000003-1a2b-4c3d-8e5f-000000000001"
CONTROL_UUID = "be000004-1a2b-4c3d-8e5f-000000000001"
STATUS_UUID = "be000005-1a2b-4c3d-8e5f-000000000001"
TARGET_SIZE_MM = 12
BATTERY_REPORT_S = 30


def battery_percent(raw_adc):
    raw_adc = max(0, min(65535, raw_adc))
    volts = raw_adc / 65535.0 * 3.3 * 2  # assumed 1:1 divider; calibrate!
    return max(0, min(100, int((volts - 3.3) / 0.9 * 100)))


def main():
    if not ON_HARDWARE:
        print("Ear Ruby v3 firmware sketch: run on CircuitPython BLE hardware.")
        print("Advertises", ADVERTISED_NAME, SERVICE_UUID,
              "target ~%dmm, UNTESTED" % TARGET_SIZE_MM)
        return
    # Hardware bring-up TODO (see docs/hardware-testing.md):
    # 1. BLE GATT service above, bonding+encryption required.
    # 2. Audio-in notify/write -> amp -> transducer, volume from control.
    # 3. Battery read+notify every 30 s; status notify on state change.
    # 4. On disconnect: stop audio, re-advertise (fast 30 s, then slow).
    raise NotImplementedError("hardware bring-up not done yet")


if __name__ == "__main__":
    main()
