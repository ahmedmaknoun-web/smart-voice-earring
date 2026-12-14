"""Beru lip stud microphone firmware (CircuitPython-style). Code only.

External lip stud, MEMS mic only, close to voice. Streams BLE audio.
IDLE: VAD gate, only voice-active packets (wake word spotting).
LISTENING: stream all. ANSWERING/OFF: muted (echo guard).
Guarded imports; untested on hardware, tune mic gain/VAD on board.
"""
try:
    import board  # CircuitPython hardware
    HAS_HW = True
except Exception:
    board = None
    HAS_HW = False

from protocol import (State, FLAG_START, FLAG_END, FLAG_VOICE_ACTIVE,
                      encode_audio, decode_control, encode_status)

VAD_THRESHOLD = 18  # average deviation from 128; tune on hardware

class LipMic:
    def __init__(self):
        self.state = State.IDLE
        self.sequence = 0
        self.connected = False
        self.was_active = False

    def on_control(self, data):
        self.state, _volume = decode_control(data)
        if self.state in (State.ANSWERING, State.OFF):
            self.was_active = False

    def voice_active(self, pcm):
        if not pcm:
            return False
        return sum(abs(s - 128) for s in pcm) / len(pcm) > VAD_THRESHOLD

    def process_pcm(self, pcm):
        """Return BLE packet to send, or None if gated/muted."""
        if self.state in (State.ANSWERING, State.OFF):
            return None
        active = self.voice_active(pcm)
        if self.state == State.IDLE and not active:
            self.was_active = False
            return None
        flags = 0
        if active and not self.was_active:
            flags |= FLAG_START
        if active:
            flags |= FLAG_VOICE_ACTIVE
        if not active and self.was_active:
            flags |= FLAG_END
        self.was_active = active
        packet = encode_audio(self.sequence, flags, pcm)
        self.sequence = (self.sequence + 1) & 0xFF
        return packet

    def battery_percent(self):
        return 100  # TODO(board): LiPo ADC curve

    def status_packet(self, charging=False):
        return encode_status(self.state, self.battery_percent(), charging)

    def advertise(self):
        self.connected = False
        # TODO(board): BLE advertise as Beru-LipMic, service 0xBE10.
        # On disconnect call advertise() again for reconnect.

def main():
    mic = LipMic()
    mic.advertise()
    print("Beru-LipMic firmware ready, state:", mic.state.name)

if __name__ == "__main__":
    main()
