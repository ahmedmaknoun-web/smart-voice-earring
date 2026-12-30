# Privacy & Security

- Visible device, no camera. The microphone-active state is always
  shown in the dashboard; private mode is a hard off that also leaves
  the listening state immediately and never reopens the mic by itself.
- Audio is never stored by this app. Conversation history is in memory
  only, can be disabled (`KEEP_HISTORY=0`), and can be deleted from
  the dashboard.
- **Live speech-to-text sends audio to Google.** The optional voice
  path uses SpeechRecognition's Google Web Speech API. Captured audio
  leaves the device for transcription, including phrases spoken before
  the wake word, because there is no on-device acoustic wake-word
  model yet. Text mode and private mode avoid this entirely.
- Questions are sent to the AI provider you configure. API keys are
  read from environment variables only, and log lines are redacted for
  likely secrets.
- BLE: OS bonding + encryption are required before voice data flows,
  plus a paired-device allowlist. On-air encryption is the BLE stack's
  job and must be verified on real hardware — it is not claimed here.
- Voiceprint is experimental wake-word gating only, **never
  authentication**. A recording or similar voice can fool it. Do not
  commit a voiceprint profile; it is git-ignored by default.
- Answer privacy is not guaranteed: an earlobe speaker leaks sound.
  See [ACOUSTICS_AND_FORM_FACTOR.md](ACOUSTICS_AND_FORM_FACTOR.md).
