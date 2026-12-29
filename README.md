# 💎 Smart Voice Earring — V3

*Your voice. Your assistant. Your world.*

A discreet AI-powered wearable assistant: **Ear Ruby** (speaker piece) +
**Lip Microphone** (voice capture) + **Phone Brain** (STT → AI → TTS).
Wake it with **"beru"**, ask in Arabic/Tunisian, English, or French, hear a
short spoken answer in your ear. Say **"end"** to stop.

> **Honest status: no hardware exists yet.** This repo is the tested phone
> software loop plus design notes. Whether the answer is actually *private*
> depends on speaker placement — a speaker on the earlobe is far from the
> ear canal, leaks sound, and is weak in noise compared with a sealed
> in-ear driver. The form factor (ear clip near the tragus vs bone
> conduction behind the ear vs earlobe speaker as a fashion variant) is
> **pending prototype measurements**, not decided. Read
> [docs/ACOUSTICS_AND_FORM_FACTOR.md](docs/ACOUSTICS_AND_FORM_FACTOR.md)
> before believing any privacy, volume, size or battery claim — none are
> made here.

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
| Speaker placement / form factor | ⚠️ Undecided — earlobe speaker leaks; decision pending measurements ([acoustics review](docs/ACOUSTICS_AND_FORM_FACTOR.md)) |
| Battery / size / IP claims | ❌ Not measured — no claims made |

## Architecture
See [docs/architecture.md](docs/architecture.md) ·
[Acoustics & form factor](docs/ACOUSTICS_AND_FORM_FACTOR.md) ·
[Bluetooth protocol](docs/bluetooth-protocol.md) ·
[Privacy & security](docs/privacy-security.md) ·
[Hardware testing](docs/hardware-testing.md) ·
[Roadmap](docs/roadmap.md) · [V2 audit](AUDIT_V2.md)

Audio path: prototype on custom GATT (16 kHz/8-bit = 128 kbit/s, MTU 247);
product SoC should target BLE Audio/LC3 if supported — see
`evaluate_audio_path()` in `app/bluetooth_manager.py`.

## Run
```bash
python3 run.py --demo          # scripted loop, simulated device
python3 run.py --web --sim-device   # phone dashboard http://127.0.0.1:8766
python3 run.py --text
AI_API_KEY=... AI_MODEL=gpt-4o-mini python3 run.py   # real AI (env only!)
python3 -m unittest discover -s tests                # 31 tests
```
Optional live voice/BLE: `pip install -r requirements-optional.txt`
(SpeechRecognition, PyAudio, pyttsx3, bleak). Never commit API keys.

## Privacy
Mic indicator always visible · private mode hard-off · audio never stored
by default · history deletable · voiceprint is experimental gating,
**never authentication**.

## Roadmap
V3 software integration → V4 real audio → V5 hardware prototype →
V6 security/reliability → V7 refinement. Targets (95% wake accuracy, <3 s
response, 1 h stability) are goals to measure on hardware, not results.
