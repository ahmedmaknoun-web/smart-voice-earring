# Beru Earring — Firmware Code Only

No applications, no pages, no app code. Only earring firmware code.

- `ear_ruby.py` — 8mm ear ruby: speaker + BLE + battery.
- `lip_mic.py` — external lip stud: MEMS microphone only, VAD, BLE streaming, muted while answering.
- `protocol.py` — shared BLE UUIDs, states IDLE/LISTENING/ANSWERING/OFF, packets.

Phone/computer is only a BLE peer for wake word "beru", stop word "end", voiceprint and AI answers. No camera.

Honest status: firmware starting points, untested on hardware. Pins, mic gain, VAD threshold, speaker gain and battery curve need bring-up tuning. At 8mm, battery is roughly 1–2 hours. Product version needs 128-bit UUIDs with BLE bonding/encryption.
