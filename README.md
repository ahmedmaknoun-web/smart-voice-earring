> Honest status: hardware not built; BLE not tested. MIT 2026.

# SMART VOICE EARRING – BERU AI

## Project Overview

Smart Voice Earring is an AI-powered wearable jewelry concept designed to integrate intelligent voice interaction into everyday accessories.

The system consists of two coordinated components:

- **Ear Ruby:** An ultra-compact audio-output earring with a target diameter of 8 mm, designed to deliver the AI assistant's spoken responses.
- **Lip Microphone:** A separate lip-area jewelry component equipped with a miniature microphone for capturing the user's voice.

Both components connect to Beru AI, the intelligent software system responsible for speech recognition, AI processing, response generation, and text-to-speech conversion.

## Main Objective

To create a new category of wearable AI technology that combines jewelry, compact electronics, and natural voice interaction.

## Long-Term Vision

To develop Smart Voice Earring into a practical, comfortable, privacy-conscious, and commercially viable personal AI assistant.

## Development Status

The software prototype has been developed and tested. Real hardware integration, audio transmission, miniaturization, battery performance, and physical validation remain development priorities.

---

# 💎 Smart Voice Earring — V3

*Your voice. Your assistant. Your world.*

A discreet AI-powered wearable assistant: **Ear Ruby** (speaker piece) + **Lip Microphone** (voice capture) + **Phone Brain** (STT → AI → TTS). Wake it with **"beru"**, ask in Arabic/Tunisian, English, or French, hear a short spoken answer privately in your ear. Say **"end"** to stop.

![Dashboard preview](docs/dashboard-preview.png)
*Dashboard UI preview with simulated data — not a hardware photo.*

## Honest status

| Area | Status |
|---|---|
| Phone software loop (wake→STT→AI→TTS) | ✅ Implemented + tested (text/simulated) |
| Bluetooth manager (discovery, reconnect, battery, allowlist) | ✅ Code + simulated transport tested |
| Real BLE on physical units | ⚠️ Code ready (bleak), **not hardware-tested** |
| Audio VAD / endpointing / noise gate | ✅ Implemented + unit-tested |
| AI (provider switch, context, cost guards) | ✅ Env-key, OpenAI-compatible + offline demo |
| Wake word "Beru" | ✅ Token-exact + cooldown; acoustic model = hardware phase |
| Phone dashboard PWA (dark premium) | ✅ Local web UI, smoke-tested |
| Hardware prototype | ❌ Not built yet (~12 mm first target, not 8 mm) |
| Battery / size / IP claims | ❌ Not measured — no claims made |

## Architecture

See [docs/architecture.md](docs/architecture.md) · [Bluetooth protocol](docs/bluetooth-protocol.md) · [Privacy & security](docs/privacy-security.md) · [Hardware testing](docs/hardware-testing.md) · [Roadmap](docs/roadmap.md) · [V2 audit](AUDIT_V2.md)

Audio path: prototype on custom GATT (16 kHz/8-bit = 128 kbit/s, MTU 247); commercial route = Bluetooth LE Audio (LC3, TMAP) on a qualified SoC — see docs.

## Run (demo, no keys, no hardware)

```bash
pip install -r requirements.txt
python run.py --text          # text demo (offline AI)
python run.py --dashboard     # http://127.0.0.1:8765
python -m pytest -q
```

Copy `.env.example` → `.env` for a real AI provider. Keys stay local — never commit `.env`.

## Privacy & safety

- Mic is off by default; wake/listen state is shown in the dashboard.
- Allowlisted Bluetooth devices only; no silent pairing, no remote activation.
- Conversations are not stored by default; logs redact secrets.

## Roadmap (honest order)

1. Bench prototype (~12 mm): BLE audio + battery measurement.
2. Audio quality + VAD tuning on real microphones.
3. Miniaturization toward 8 mm only after bench validation.
4. Compliance (radio, battery, skin-contact) before any sale.

MIT — see `LICENSE`. Concept & code: Ahmed Maknoun.
