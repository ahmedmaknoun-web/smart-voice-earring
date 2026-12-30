"""Bluetooth Manager (V3): one async interface for simulated + real BLE.

Fixes the V2 async mismatch: Assistant, SimulatedTransport and BleTransport
all speak async here. Real BLE (bleak) is real code but UNTESTED until
physical Ear Ruby / Lip Mic units exist. Pairing/bonding is done by the OS;
this layer only connects to allowlisted device names/addresses and must be
used with bonding+encryption enabled on the peripherals.
"""
import asyncio
import inspect

from .device import DeviceError, SimulatedDevice, reconnect_delays
from .logging_setup import get_logger
from .protocol import (EAR_AUDIO_IN_UUID, EAR_BATTERY_UUID, EAR_CONTROL_UUID,
                       EAR_SERVICE_UUID, LIP_AUDIO_OUT_UUID, LIP_BATTERY_UUID,
                       LIP_CONTROL_UUID, LIP_SERVICE_UUID, encode_control)

log = get_logger("smart_voice_earring.bluetooth")

# --- Audio-path evaluation (honest engineering, not a claim) ----------------
def evaluate_audio_path(sample_rate_hz=16000, bits_per_sample=8, mtu=247,
                        connection_interval_ms=30):
    """Compare transport options for the voice link.

    Custom GATT: 16 kHz x 8-bit = 128 kbit/s payload. With 180-byte payloads
    that is ~89 packets/s; at a 30 ms connection interval each event must
    carry ~3 packets (needs MTU 247 + multiple packets/event + DLE). Feasible
    on modern BLE 5 SoCs for mono voice, tight on BLE 4.x.
    BLE Audio (LC3, BLE 5.2+): designed for this, ~16-32 kbit/s good voice,
    but needs LC3-capable SoC + phone OS support.
    Classic A2DP/HFP: best phone compatibility for ear speaker, but higher
    power and larger module; poor fit for a ~12 mm ear piece.
    Recommendation: prototype on custom GATT (works today, any BLE5 devkit),
    design the product SoC choice around BLE Audio/LC3 if the chosen chip
    and target phones support it; keep Classic only as fallback for ear.
    """
    if sample_rate_hz <= 0 or bits_per_sample <= 0 or mtu <= 0 \
            or connection_interval_ms <= 0:
        raise ValueError("audio-path parameters must be > 0")
    payload_bps = sample_rate_hz * bits_per_sample
    packets_per_s = payload_bps / 8 / 180
    return {
        "custom_gatt_payload_kbps": round(payload_bps / 1000),
        "custom_gatt_packets_per_s": round(packets_per_s, 1),
        "packets_per_connection_event": round(
            packets_per_s * connection_interval_ms / 1000, 2),
        "mtu_assumed": mtu,
        "ble_audio_lc3_kbps": "16-32 (voice, if SoC+phone support BLE 5.2)",
        "classic_a2dp_hfp": "compatible but power/size cost for ear piece",
        "recommendation": ("Prototype: custom GATT. Product: BLE Audio/LC3 "
                           "SoC if supported; Classic only as ear fallback."),
        "verified_on_hardware": False,
    }


class SimulatedTransport:
    """Async adapter over V2 SimulatedDevice (tested). Not hardware."""
    name = "simulated"

    def __init__(self, device=None):
        self.device = device or SimulatedDevice()
        self.notifications = asyncio.Queue()

    async def discover(self, timeout=5):
        return [{"name": "Beru-Ear", "address": "SIM-EAR", "rssi": -45},
                {"name": "Beru-LipMic", "address": "SIM-LIP", "rssi": -48}]

    async def connect(self):
        return self.device.connect()

    async def disconnect(self):
        self.device.disconnect()

    @property
    def connected(self):
        return self.device.connected

    async def send_control(self, state, volume=70):
        self.device.send_control(state, volume)

    async def send_audio_packet(self, packet):
        return self.device.send_audio_packet(packet)

    async def battery(self, role=None):
        return self.device.battery()

    def status(self):
        return dict(self.device.status(), transport=self.name)


class BleTransport:
    """Real BLE via bleak (optional). UNTESTED on hardware."""
    name = "ble"
    CHARS = {"ear_audio_in": EAR_AUDIO_IN_UUID, "ear_battery": EAR_BATTERY_UUID,
             "ear_control": EAR_CONTROL_UUID, "lip_audio_out": LIP_AUDIO_OUT_UUID,
             "lip_battery": LIP_BATTERY_UUID, "lip_control": LIP_CONTROL_UUID}
    SERVICES = {"ear": EAR_SERVICE_UUID, "lip": LIP_SERVICE_UUID}

    def __init__(self, config, allowed_names=None):
        self.config = config
        self.clients = {}
        self.notifications = asyncio.Queue()
        self.allowed_names = set(allowed_names or
                                 [config.ble_ear_name, config.ble_lip_name])

    def _bleak(self):
        try:
            import bleak
            return bleak
        except ImportError as e:
            raise DeviceError("bleak not installed: pip install bleak") from e

    async def discover(self, timeout=5):  # pragma: no cover - hardware
        bleak = self._bleak()
        found = await bleak.BleakScanner.discover(timeout=timeout)
        return [{"name": d.name, "address": d.address,
                 "rssi": getattr(d, "rssi", None)} for d in found
                if d.name in self.allowed_names]

    async def connect(self):  # pragma: no cover - hardware
        bleak = self._bleak()
        try:
            for role, name in (("ear", self.config.ble_ear_name),
                               ("lip", self.config.ble_lip_name)):
                if name not in self.allowed_names:
                    raise DeviceError(
                        "device %s not in paired allowlist" % name)
                device = await bleak.BleakScanner.find_device_by_name(
                    name, timeout=10)
                if device is None:
                    raise DeviceError("%s (%s) not found" % (role, name))
                # OS bonding/encryption required before voice data flows.
                client = bleak.BleakClient(device)
                await client.connect()
                self.clients[role] = client
                if role == "lip":
                    await client.start_notify(
                        LIP_AUDIO_OUT_UUID,
                        lambda _c, data: self.notifications.put_nowait(
                            bytes(data)))
                log.info("BLE %s connected", role)
        except Exception:
            await self.disconnect()   # never leave one piece connected
            raise
        return True

    async def disconnect(self):  # pragma: no cover - hardware
        for client in self.clients.values():
            try:
                await client.disconnect()
            except Exception:
                pass
        self.clients = {}

    @property
    def connected(self):
        return set(self.clients) == {"ear", "lip"} and all(
            c.is_connected for c in self.clients.values())

    async def send_control(self, state, volume=70):  # pragma: no cover
        if set(self.clients) != {"ear", "lip"}:
            raise DeviceError("ear and lip must both be connected")
        data = encode_control(state, volume)
        for role in ("ear", "lip"):
            await self.clients[role].write_gatt_char(
                self.CHARS[role + "_control"], data)

    async def send_audio_packet(self, packet):  # pragma: no cover
        client = self.clients.get("ear")
        if client is None:
            raise DeviceError("ear not connected")
        await client.write_gatt_char(EAR_AUDIO_IN_UUID, bytes(packet),
                                     response=False)
        return 0

    async def battery(self, role="ear"):  # pragma: no cover - hardware
        if role not in ("ear", "lip"):
            raise DeviceError("unknown role %r (ear or lip)" % (role,))
        client = self.clients.get(role)
        if client is None:
            raise DeviceError("%s not connected" % role)
        data = await client.read_gatt_char(self.CHARS[role + "_battery"])
        return data[0] if data else None

    def status(self):
        return {"connected": self.connected, "transport": self.name,
                "roles": sorted(self.clients), "verified_on_hardware": False}


class BluetoothManager:
    """Connection state machine + auto-reconnect with backoff (async)."""

    def __init__(self, transport, max_attempts=5, base_delay_s=1.0,
                 sleep=asyncio.sleep):
        if max_attempts < 1 or base_delay_s < 0:
            raise ValueError("max_attempts must be >= 1, delay >= 0")
        self.transport = transport
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s
        self._sleep = sleep
        self.state = "disconnected"   # disconnected|connecting|connected|error
        self.last_error = None
        self.reconnects = 0
        self._explicitly_disconnected = False

    async def discover(self, timeout=5):
        return await self.transport.discover(timeout)

    async def connect(self):
        self._explicitly_disconnected = False
        self.state = "connecting"
        last = None
        for i, delay in enumerate([0] + reconnect_delays(
                self.max_attempts - 1, self.base_delay_s)):
            if delay:
                await self._sleep(delay)
            try:
                await self.transport.connect()
                self.state, self.last_error = "connected", None
                if i:
                    self.reconnects += 1
                return True
            except Exception as e:
                last, self.last_error = e, str(e)
                log.warning("BT connect attempt %d failed: %s", i + 1, e)
        self.state = "error"
        raise DeviceError("could not connect after %d attempts"
                          % self.max_attempts) from last

    async def ensure_connected(self):
        if self.transport.connected:
            self.state = "connected"   # transport may pre-date the manager
            return True
        if self._explicitly_disconnected:
            raise DeviceError("device was disconnected on purpose; "
                              "call connect() to reconnect")
        return await self.connect()

    async def disconnect(self):
        self._explicitly_disconnected = True
        await self.transport.disconnect()
        self.state = "disconnected"

    async def send_control(self, state, volume=70):
        await self.ensure_connected()
        result = self.transport.send_control(state, volume)
        if inspect.isawaitable(result):
            await result

    async def battery(self, role=None):
        await self.ensure_connected()
        result = self.transport.battery(role) if role else \
            self.transport.battery()
        return await result if inspect.isawaitable(result) else result

    def status(self):
        if self.transport.connected and self.state == "disconnected" \
                and not self._explicitly_disconnected:
            self.state = "connected"
        return {"bt_state": self.state, "last_error": self.last_error,
                "reconnects": self.reconnects,
                "device": self.transport.status()}
