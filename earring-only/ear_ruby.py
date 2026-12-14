"""Beru ear ruby 8mm firmware (CircuitPython-style). Code only, no app.

Hardware: nRF52840, bone-conduction speaker + amp, 20-30 mAh LiPo,
pogo-pin charging. Plays answer audio only in user's ear.
Guarded imports so this file compiles on desktop; on hardware, wire
BLE characteristics from protocol.py to your board's BLE library.
Untested on hardware: pins/gain/battery curve need bring-up tuning.
"""
try:
    import board, analogio, pwmio  # CircuitPython hardware
    HAS_HW = True
except Exception:
    board = analogio = pwmio = None
    HAS_HW = False

from protocol import State, decode_audio, decode_control, encode_status

class EarRuby:
    def __init__(self):
        self.state = State.IDLE
        self.volume = 70
        self.connected = False
        self.last_sequence = None
        self.speaker = None
        self.battery_adc = None
        if HAS_HW:
            # TODO(board): set real pins for speaker PWM and battery ADC.
            pass

    def battery_percent(self):
        if not HAS_HW or self.battery_adc is None:
            return 100
        # TODO(board): convert ADC voltage with LiPo curve 3.0V..4.2V.
        return 100

    def on_control(self, data):
        self.state, self.volume = decode_control(data)
        if self.state != State.ANSWERING:
            self.flush_audio()

    def on_audio_packet(self, packet):
        sequence, flags, pcm = decode_audio(packet)
        if self.last_sequence is not None and sequence != (self.last_sequence + 1) & 0xFF:
            pass  # dropped packet: keep playing, do not stall
        self.last_sequence = sequence
        if self.state != State.ANSWERING:
            return
        self.play_pcm(pcm)

    def play_pcm(self, pcm):
        # Scale 8-bit unsigned PCM by volume; drive bone-conduction amp.
        gain = self.volume / 100.0
        samples = bytes(max(0, min(255, int((s - 128) * gain) + 128)) for s in pcm)
        if HAS_HW and self.speaker is not None:
            pass  # TODO(board): write samples at 16 kHz to speaker
        return samples

    def flush_audio(self):
        self.last_sequence = None

    def status_packet(self, charging=False):
        return encode_status(self.state, self.battery_percent(), charging)

    def advertise(self):
        """Fast advertise 30s after boot/disconnect, then slow. Reconnect loop."""
        self.connected = False
        # TODO(board): start BLE advertising as Beru-Ear, service 0xBE00.
        # On disconnect call advertise() again.

def main():
    ear = EarRuby()
    ear.advertise()
    print("Beru-Ear firmware ready, state:", ear.state.name)

if __name__ == "__main__":
    main()
