"""Mouth-side microphone firmware sketch v3 (CircuitPython-style).
UNTESTED ON HARDWARE.

Visible earring piece worn near the mouth, microphone only. No camera.
First prototype ~12 mm class test unit; mic-active must be visible to the
user (status flag + phone UI). Never record secretly.
"""
try:
    import board  # noqa
    ON_HARDWARE = True
except ImportError:
    ON_HARDWARE = False

ADVERTISED_NAME = "Beru-LipMic"
SERVICE_UUID = "be000011-1a2b-4c3d-8e5f-000000000001"
AUDIO_OUT_UUID = "be000012-1a2b-4c3d-8e5f-000000000001"
BATTERY_UUID = "be000013-1a2b-4c3d-8e5f-000000000001"
CONTROL_UUID = "be000014-1a2b-4c3d-8e5f-000000000001"
STATUS_UUID = "be000015-1a2b-4c3d-8e5f-000000000001"
VAD_THRESHOLD = 0.02  # tune on hardware


def frame_energy(samples):
    if not samples:
        return 0.0
    return sum(abs(s) for s in samples) / len(samples) / 32768.0


def main():
    if not ON_HARDWARE:
        print("Mouth-side mic v3 firmware sketch: run on CircuitPython BLE hardware.")
        print("Advertises", ADVERTISED_NAME, SERVICE_UUID, "UNTESTED")
        return
    # Hardware bring-up TODO (see docs/hardware-testing.md):
    # 1. PDM MEMS mic 16 kHz; no streaming in IDLE (wake strategy is
    #    still to be proven), stream only in LISTENING,
    #    mute in ANSWERING. Sequence + CRC per app/protocol.py.
    # 2. Battery/status notify; mic-active flag while streaming.
    # 3. On disconnect: stop streaming, re-advertise with backoff.
    raise NotImplementedError("hardware bring-up not done yet")


if __name__ == "__main__":
    main()
