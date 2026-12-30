# Smart Voice Earring

**Project:** https://github.com/ahmedmaknoun-web/smart-voice-earring

A visible, no-camera voice-assistant earring concept, with the phone as
the brain.

The design has two visible pieces and a phone:

- **Ear Ruby** — an earring with a ruby-style stone, a small speaker, a
  Bluetooth radio, and a battery. It plays the assistant's answers.
- **Mouth-side microphone earring** — a second visible earring piece
  worn near the mouth, holding only a microphone.
- **Phone Brain** — the phone runs speech-to-text, the AI request, and
  text-to-speech, and talks to both pieces over Bluetooth Low Energy.

Say the wake word **"beru"** to start listening, ask a question in
Arabic/Tunisian, English, or French, and hear a short spoken answer
through the ear piece. Say **"end"** to stop. You can also ask in the
same breath: *"beru, what time is it?"*

![Dashboard preview](docs/dashboard-preview.png)

*Phone dashboard preview with simulated device data. This is a UI
preview, not a photo of hardware — no hardware exists yet.*

## Honest status

**No hardware has been built.** This repository is the phone-side
software, a simulated device, firmware sketches, and design notes. It
proves the software loop in simulation; it does not prove that the
earring can be built at the target size, that answers stay private, or
that the battery lasts any particular time.

| Area | Status |
|---|---|
| Phone software loop (wake → STT → AI → TTS) | Implemented and unit-tested with text input |
| Simulated BLE device (connect, retry, battery, packet loss) | Implemented and tested |
| Real BLE client code (bleak) | Code-ready, **not tested on physical units** |
| Wake word "beru" | Token-exact text matching with cooldown; no acoustic wake-word model yet, accuracy in noise unproven |
| Speech-to-text | Optional live path via Google Web Speech API; Tunisian-dialect accuracy unproven |
| AI answers | Any OpenAI-compatible endpoint via environment key, plus a clearly labelled offline demo |
| Voice activity detection / noise gate | Implemented and unit-tested on synthetic frames |
| Dashboard | Local web UI (PWA shell), tested against the simulated device |
| Hardware prototype | **Not built.** First prototype target is about **12 mm**; **8 mm is a later shrink target**, not a current size |
| Battery, audio quality, comfort, weight | **Unmeasured — no claims are made** |
| Answer privacy | **Not guaranteed.** A speaker on the earlobe is far from the ear canal and leaks sound; see the acoustics review |

Read [docs/ACOUSTICS_AND_FORM_FACTOR.md](docs/ACOUSTICS_AND_FORM_FACTOR.md)
before believing any privacy, volume, size, or battery claim. None are
made here. Speaker placement (earlobe speaker, clip near the tragus, or
bone conduction behind the ear) is still an open decision that needs
prototype measurements.

## Features

- Async assistant state machine: idle → listening → answering, with
  "end" as a hard stop from any state.
- Token-exact wake-word detection ("beru," wakes; "berube" does not),
  cooldown against double triggers, push-to-talk mode, and
  wake-plus-question in one utterance.
- Private mode: a hard microphone-off state that also leaves the
  listening state immediately.
- Conversation context that is bounded, optional, and deletable from
  the dashboard.
- AI provider switching (OpenAI-compatible or offline demo) with daily
  request/token cost guards. Failed calls still count against the
  guard, so a retry loop cannot run up a bill.
- BLE protocol with 128-bit UUIDs, sequence numbers, and CRC-16 packet
  integrity; simulated transport for tests and a bleak-based real
  transport that is code-ready but hardware-untested.
- Battery reporting with low-battery alerts (simulated values today).
- Experimental voiceprint gating of the wake word. It is a pitch
  profile only and is **never authentication** — a recording or a
  similar voice can fool it.
- Log redaction for API keys and similar secrets.

## How to run

Core code and tests need only the Python standard library
(Python 3.10+; developed and tested on 3.12).

```bash
python3 run.py --demo                # scripted loop, simulated device
python3 run.py --text                # type "beru", ask, type "end"
python3 run.py --web --sim-device    # dashboard at http://127.0.0.1:8766
python3 run.py --text --push-to-talk # each line is a question
python3 run.py --text --private-mode # start with the microphone hard-off
python3 -m unittest discover -s tests   # 48 tests
```

Without an API key, answers come from a clearly labelled offline demo.
For real AI answers, set the key in your environment — never in code:

```bash
export AI_API_KEY="your-key-here"
export AI_MODEL="gpt-4o-mini"        # optional
export AI_BASE_URL="https://api.openai.com/v1"   # optional
python3 run.py --text
```

See [.env.example](.env.example) for every supported variable
(`STT_LANGUAGE`, `WAKE_ENABLED`, `KEEP_HISTORY`, daily AI limits, and
more). Invalid values fail fast with a clear error instead of a
traceback.

Optional live voice and real BLE need extra packages:

```bash
pip install -r requirements-optional.txt
python3 run.py                       # voice if a microphone is available
```

## Privacy notes

- This app never stores audio. Conversation history is in memory only,
  can be disabled with `KEEP_HISTORY=0`, and can be deleted from the
  dashboard.
- The microphone-active state is always shown in the dashboard, and
  private mode blocks processing entirely.
- **Live speech-to-text sends audio to Google.** The optional voice
  path uses SpeechRecognition's Google Web Speech API, so captured
  audio leaves the device for transcription — including phrases spoken
  before the wake word, because the wake check runs on the transcript.
  There is no on-device acoustic wake-word model yet. Use text mode or
  private mode if that is not acceptable.
- Questions are sent to whichever AI provider you configure.
- API keys are read from environment variables only.

## Repository layout

```text
app/         Phone-side software: assistant, AI, STT/TTS, audio VAD,
             BLE manager, protocol, security, dashboard
firmware/    CircuitPython-style sketches for the two earring pieces
             (untested; they describe the intended bring-up)
tests/       48 unit tests (standard library only)
docs/        Architecture, BLE protocol, privacy, hardware test plan,
             acoustics/form-factor review, roadmap
run.py       Command-line entry point
```

## Documentation

- [Architecture](docs/architecture.md)
- [Bluetooth protocol](docs/bluetooth-protocol.md)
- [Acoustics and form factor](docs/ACOUSTICS_AND_FORM_FACTOR.md)
- [Privacy and security](docs/privacy-security.md)
- [Hardware testing plan](docs/hardware-testing.md)
- [Roadmap](docs/roadmap.md)

## Roadmap

1. Real-audio prototype on a phone/computer microphone and speaker.
2. First hardware prototype at about 12 mm; measure battery, heat,
   comfort, leakage, and intelligibility before shrinking toward 8 mm.
3. On-device wake word and Tunisian-dialect STT evaluation with real
   recordings.
4. Reliability and security pass: reconnect behaviour, bonding and
   encryption on real units, one-hour stability.

Targets such as wake-word accuracy or response time are goals to
measure on hardware, not results.

## Author

**Ahmed Maknoun** — Tunisian student building web, database, Python,
and AI-system projects.

## License

MIT — see [LICENSE](LICENSE).
