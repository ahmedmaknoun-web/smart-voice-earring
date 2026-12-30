# Architecture

Smart Voice Earring is a visible, no-camera concept: an Ear Ruby
speaker earring, a mouth-side microphone earring, and the phone as the
brain. **No hardware exists yet** — the diagram shows the intended
system; today the ear/mouth pieces are simulated and the real BLE
transport is code-ready but untested on physical units.

```mermaid
flowchart LR
  Lip[Mouth-side microphone earring] -->|BLE audio notify| BT[Bluetooth Manager]
  BT --> VAD[VAD + noise gate] --> STT[STT ar-TN/en-US/fr-FR]
  STT --> Wake[Wake word: beru] --> Conv[Conversation Manager]
  Conv --> AI[AI Engine: provider switch + cost guard]
  AI --> TTS[TTS] --> BT --> Ear[Ear Ruby speaker earring]
  UI[Phone Dashboard] --> BT
  UI --> Conv
  Sec[Privacy/Security] -.-> Wake
  Sec -.-> Conv
```

Important honesty notes:

- The wake check currently runs on the **transcript**, not on an
  on-device acoustic model. In live voice mode that means captured
  audio is sent to Google for transcription before the wake word is
  checked. An on-device wake word is a hardware-phase goal.
- Simulated transport is what the tests and dashboard exercise today.
  The bleak-based real transport shares the same interface but has
  never talked to a physical earring.
- First hardware prototype target is about 12 mm; 8 mm is a later
  shrink target. Battery, audio, and privacy behaviour are unmeasured.

Modules: `assistant` (async state machine), `bluetooth_manager`,
`device`, `protocol`, `audio` (VAD/noise gate), `stt`, `wake_word`,
`conversation`, `ai`, `tts`, `battery`, `security`, `voiceprint`
(experimental), `web_ui`, `config`.
