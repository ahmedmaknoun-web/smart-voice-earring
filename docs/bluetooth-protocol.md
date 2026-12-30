# Bluetooth LE protocol — GATT specification

Status: **specified and simulated; not tested on physical hardware.**
Bonding + encryption are mandatory before voice data flows in any product.

## Ear ruby (speaker) — advertises `Beru-Ear`
Service `be000001-1a2b-4c3d-8e5f-000000000001`

| Characteristic | UUID suffix | Properties | Direction | Format |
|---|---|---|---|---|
| Audio in | `be000002-…` | Write without response | phone → ear | audio packet |
| Battery | `be000003-…` | Read + Notify | ear → phone | uint8 percent 0–100 |
| Control | `be000004-…` | Write | phone → ear | [state, volume 0–100] |
| Status | `be000005-…` | Read + Notify | ear → phone | [state, battery %, flags] |

## Mouth-side microphone — advertises `Beru-LipMic`
Service `be000011-1a2b-4c3d-8e5f-000000000001`

| Characteristic | UUID suffix | Properties | Direction | Format |
|---|---|---|---|---|
| Audio out | `be000012-…` | Notify | lip → phone | audio packet |
| Battery | `be000013-…` | Read + Notify | lip → phone | uint8 percent 0–100 |
| Control | `be000014-…` | Write | phone → lip | [state, volume] |
| Status | `be000015-…` | Read + Notify | lip → phone | [state, battery %, flags] |

Also expose standard Battery Service `0x180F` / level `0x2A19` for OS UI.

## Audio packet
`[seq u16 LE][flags u8][PCM payload ≤180 B][CRC-16 u16 LE]`
- 16 kHz mono 8-bit unsigned PCM (prototype; product should use LC3/Opus).
- Flags: `0x01` start of utterance, `0x02` end, `0x04` voice active.
- Receiver verifies CRC, tracks sequence gaps (packet loss), drops corrupt
  packets and logs the loss count.

## States / status flags
States: 0 IDLE, 1 LISTENING, 2 ANSWERING, 3 OFF, 4 ERROR.
Status flags: `0x01` charging, `0x02` low battery (<15%), `0x04` mic active.

## Connection behaviour
- Battery + status notify every 30 s and on change.
- On disconnect: stop audio/streaming, re-advertise fast 30 s then slow.
- Phone reconnects with exponential backoff (1 s, 2 s, 4 s, …; 5 attempts).
- Mic does not stream in IDLE or OFF, streams in LISTENING, and is
  muted in ANSWERING. How the wake word is detected without streaming
  (on-device acoustic model vs push-to-talk) is still to be proven on
  hardware; until then the phone-side software checks transcripts.
  Mic-active must be visible to the user whenever it streams.
