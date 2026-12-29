# Architecture (V3)
```mermaid
flowchart LR
  Lip[Lip Microphone] -->|BLE audio notify| BT[Bluetooth Manager]
  BT --> VAD[VAD + noise gate] --> STT[STT ar-TN/en-US/fr]
  STT --> Wake[Wake word Beru] --> Conv[Conversation Manager]
  Conv --> AI[AI Engine: provider switch + cost guard]
  AI --> TTS[TTS] --> BT --> Ear[Ear Ruby]
  UI[Phone Dashboard PWA] --> BT
  UI --> Conv
  Sec[Privacy/Security] -.-> Wake
  Sec -.-> Conv
```
Modules: bluetooth_manager, audio (VAD/noise), stt, wake_word, conversation,
ai, tts, battery, security, voiceprint (experimental), web_ui, assistant (async).
