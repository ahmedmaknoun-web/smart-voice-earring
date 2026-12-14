# Beru BLE Protocol

Shared protocol between the ear ruby, the lip mic, and the phone app.
Constants live in `beru-protocol.h` — copy that header next to both
firmware sketches. Voice only: no camera, no covert features.

## Roles

| Piece | Job |
|---|---|
| Ear ruby 8mm stud | Bone-conduction speaker + BLE + tiny battery. Plays answers only in the user's ear. |
| Lip stud (outside the mouth) | MEMS microphone only, close to the voice. Streams mic audio to the phone. |
| Phone | The brain: wake word `beru` / `بيرو`, stop word `end`, voiceprint check, speech-to-text, AI answer, text-to-speech back to the ear. |

## BLE services & characteristics

Ear ruby — advertised name `Beru-Ear`, service `0xBE00`:

| UUID | Direction | Content |
|---|---|---|
| `0xBE01` audio-in | phone → ear, write without response | TTS answer audio packets |
| `0xBE02` battery | read + notify | `uint8` percent 0–100 |
| `0xBE03` control | phone → ear, write | `BeruControl` (state + volume) |
| `0xBE04` status | read + notify | `BeruStatus` (state + battery + flags) |

Lip mic — advertised name `Beru-LipMic`, service `0xBE10`:

| UUID | Direction | Content |
|---|---|---|
| `0xBE11` audio-out | lip → phone, notify | Microphone audio packets |
| `0xBE12` battery | read + notify | `uint8` percent 0–100 |
| `0xBE13` control | phone → lip, write | `BeruControl` (state; volume ignored) |
| `0xBE14` status | read + notify | `BeruStatus` |

> Prototype note: short 16-bit UUIDs and open permissions keep bring-up
> simple. A real product must use full 128-bit UUIDs with BLE bonding and
> encryption — voice audio is private and must never be readable by
> nearby strangers.

## Audio packet format

Mono PCM, 16 kHz, 8-bit unsigned samples. Max 180 payload bytes per
packet (fits a negotiated MTU of 247). Every packet, both directions:

```
byte 0      sequence number (wraps 255 -> 0; gaps = dropped packets)
byte 1      flags: 0x01 start of utterance, 0x02 end of utterance,
                   0x04 voice active (VAD)
bytes 2..   PCM samples
```

Raw PCM is a prototype shortcut. A product should use a speech codec
(LC3 / Opus) to cut radio time and save the tiny battery.

## States

The phone owns the state machine and mirrors it to both devices with a
2-byte `BeruControl { state, volume }` write whenever it changes:

| State | Meaning | Lip mic | Ear ruby |
|---|---|---|---|
| `IDLE` (0) | Waiting for wake word `beru` / `بيرو` | Streams only voice-active packets (VAD gate) so the phone can hear the wake word without burning battery on silence | Silent, low power |
| `LISTENING` (1) | Wake word heard (+ voiceprint passed), capturing the question | Streams all packets | Silent (or a soft "listening" chime) |
| `ANSWERING` (2) | Phone speaking the answer | Muted (avoids hearing its own answer) | Plays TTS packets on the bone-conduction speaker |
| `OFF` (3) | Stop word `end` heard, or user turned it off | Stops streaming | Silent |

Flow: `IDLE → (beru) → LISTENING → (question ends) → ANSWERING →
(done) → IDLE`, and `end` from any state → `OFF → IDLE` on next `beru`.

## Battery reporting

Each device notifies its battery characteristic and status packet every
30 s while connected, and immediately when crossing the low-battery
threshold (15%). Status flags: bit0 charging, bit1 low battery.
At 8mm with a 20–30 mAh cell, expect roughly **1–2 hours** of use.

## Advertising & reconnect

- On boot and after any disconnect, advertise fast (20 ms interval) for
  30 s so the phone reconnects quickly, then slow (1000 ms) to save power.
- Devices restart advertising automatically on disconnect; the phone app
  should auto-reconnect to `Beru-Ear` and `Beru-LipMic` when they reappear.
- Charging (in the case, via pogo-pin contacts) stops advertising and
  streaming; status reports the charging flag when connected.
