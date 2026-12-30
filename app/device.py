"""Device communication: simulated device (tested) + optional BLE (bleak).

The simulated device lets the full loop, reconnection backoff, battery
reporting, and packet-loss handling be tested without hardware. The BLE
client is real code but UNTESTED until physical units exist.
"""
import time

from .logging_setup import get_logger
from .protocol import (EAR_AUDIO_IN_UUID, EAR_BATTERY_UUID, EAR_CONTROL_UUID,
                       EAR_SERVICE_UUID, LIP_AUDIO_OUT_UUID, LIP_BATTERY_UUID,
                       LIP_CONTROL_UUID, LIP_SERVICE_UUID, BeruState,
                       LOW_BATTERY_PERCENT, SequenceTracker,
                       decode_audio_packet, encode_control)

log = get_logger("smart_voice_earring.device")


class DeviceError(Exception):
    pass


def reconnect_delays(max_attempts, base_delay_s):
    """Exponential backoff schedule: base, 2*base, 4*base, ..."""
    if max_attempts < 0 or base_delay_s < 0:
        raise ValueError("attempts and base delay must be >= 0")
    return [base_delay_s * (2 ** i) for i in range(max_attempts)]


class SimulatedDevice:
    """In-memory ear+lip pair for tests and demos. Not hardware."""

    def __init__(self, battery_percent=87, fail_connects=0):
        self.connected = False
        self.battery_percent = max(0, min(100, int(battery_percent)))
        self.state = BeruState.IDLE
        self.volume = 70
        self.received_audio = []
        self.tracker = SequenceTracker()
        self._fail_connects = fail_connects
        self.connect_attempts = 0

    def connect(self):
        self.connect_attempts += 1
        if self._fail_connects > 0:
            self._fail_connects -= 1
            raise DeviceError("simulated connect failure")
        self.connected = True
        log.info("simulated device connected, battery=%d%%", self.battery_percent)
        return True

    def connect_with_retry(self, max_attempts=5, base_delay_s=1.0, sleep=time.sleep):
        if max_attempts < 1:
            raise ValueError("max_attempts must be >= 1")
        last = None
        for delay in [0] + reconnect_delays(max_attempts - 1, base_delay_s):
            if delay:
                sleep(delay)
            try:
                return self.connect()
            except DeviceError as e:
                last = e
                log.warning("connect failed, will retry: %s", e)
        raise DeviceError("could not connect after %d attempts" % max_attempts) from last

    def disconnect(self):
        self.connected = False

    def send_control(self, state, volume=70):
        if not self.connected:
            raise DeviceError("not connected")
        packet = encode_control(state, volume)   # validates like the wire
        self.state, self.volume = BeruState(packet[0]), packet[1]

    def send_audio_packet(self, packet):
        if not self.connected:
            raise DeviceError("not connected")
        seq, flags, pcm = decode_audio_packet(packet)  # CRC checked here
        lost = self.tracker.check(seq)
        if lost:
            log.warning("audio packet loss: %d missing", lost)
        self.received_audio.append(pcm)
        return lost

    def battery(self):
        return self.battery_percent

    def status(self):
        return {"connected": self.connected, "state": self.state.name,
                "battery_percent": self.battery_percent,
                "low_battery": self.battery_percent < LOW_BATTERY_PERCENT,
                "packets_received": self.tracker.received,
                "packets_lost": self.tracker.lost}


class BleDevice:
    """Real BLE client via bleak (optional dependency). UNTESTED on hardware.

    GATT layout is specified in docs/bluetooth-protocol.md. Bonding +
    encryption must be enabled on the peripherals before voice data flows.
    """

    SERVICES = {"ear": EAR_SERVICE_UUID, "lip": LIP_SERVICE_UUID}
    CHARS = {"ear_audio_in": EAR_AUDIO_IN_UUID, "ear_battery": EAR_BATTERY_UUID,
             "ear_control": EAR_CONTROL_UUID, "lip_audio_out": LIP_AUDIO_OUT_UUID,
             "lip_battery": LIP_BATTERY_UUID, "lip_control": LIP_CONTROL_UUID}

    def __init__(self, config):
        self.config = config
        self.clients = {}
        self.tracker = SequenceTracker()

    async def connect(self):  # pragma: no cover - needs hardware
        try:
            from bleak import BleakClient, BleakScanner
        except ImportError as e:
            raise DeviceError("bleak not installed: pip install bleak") from e
        try:
            for role, name in (("ear", self.config.ble_ear_name),
                               ("lip", self.config.ble_lip_name)):
                device = await BleakScanner.find_device_by_name(
                    name, timeout=10)
                if device is None:
                    raise DeviceError("%s (%s) not found" % (role, name))
                client = BleakClient(device)
                await client.connect()
                self.clients[role] = client
                log.info("BLE %s connected", role)
        except Exception:
            await self.disconnect()   # never leave one piece connected
            raise
        return True

    async def disconnect(self):  # pragma: no cover - needs hardware
        for client in self.clients.values():
            try:
                await client.disconnect()
            except Exception:
                pass
        self.clients = {}

    async def send_control(self, state, volume=70):  # pragma: no cover
        if set(self.clients) != {"ear", "lip"}:
            raise DeviceError("ear and lip must both be connected")
        data = encode_control(state, volume)
        for role in ("ear", "lip"):
            await self.clients[role].write_gatt_char(
                self.CHARS[role + "_control"], data)

    async def battery(self, role="ear"):  # pragma: no cover - hardware
        if role not in ("ear", "lip"):
            raise DeviceError("unknown role %r (ear or lip)" % (role,))
        client = self.clients.get(role)
        if client is None:
            raise DeviceError("%s not connected" % role)
        data = await client.read_gatt_char(self.CHARS[role + "_battery"])
        return data[0] if data else None
