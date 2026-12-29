# V2 Technical Audit (before V3 changes)

Inspected every file in `smart-voice-earring-v2/` (app/, firmware/, tests/, docs/, run.py).

## What already worked (kept)
- Modular split: audio / stt / ai / tts / device / protocol / voiceprint / assistant.
- BLE GATT UUID layout, packet CRC-16, sequence/loss tracking, control/status codecs.
- Real AI via env key (OpenAI-compatible), labelled offline fallback, history (last 6).
- Arabic/English STT strategy (ar-TN then en-US), wake/stop words, mic indicator flag.
- Simulated device with retry backoff; 18 v2 tests; honest hardware disclaimers.

## Confirmed problems (fixed in V3)
1. **Async mismatch**: `BleDevice.connect/battery` are `async`, but `Assistant`
   and `SimulatedDevice` are synchronous; nothing could call BleDevice from the
   assistant loop. No `disconnect`, `send_control`, `send_audio`, notifications,
   discovery, pairing, or auto-reconnect on the real BLE path.
2. **No Bluetooth manager**: no scan/discovery API, no paired-device allowlist,
   no connection-state machine, no disconnect callback/reconnect loop.
3. **Audio path unevaluated**: custom GATT audio assumed; no bitrate/MTU math,
   no BLE Audio (LC3) vs Classic (A2DP/HFP) evaluation.
4. **Audio**: only a fixed energy threshold; no adaptive VAD, endpointing,
   hangover, or noise reduction.
5. **AI**: single provider shape, no conversation manager (history inside
   engine, unbounded growth of stored list), no usage/cost/rate limits,
   no provider switching, no clear/delete of context.
6. **Wake word**: substring match only (`"beru" in text` → false activations
   inside other words), no sensitivity/cooldown/enable-disable/push-to-talk.
7. **No phone app UI**, no privacy settings surface, no data-deletion path.
8. **Security**: no paired-device verification, no log redaction helper.
9. No `NotImplementedError` stubs found (grep-verified). pytest not installed
   on this VM; tests are unittest-style and run with `python3 -m unittest`.

## Still needs real hardware (not claimed in V3)
BLE connection/pairing on physical units, audio quality/latency over the air,
battery life, wake-word accuracy in noise, Tunisian dialect STT accuracy,
comfort/heat/weight. V3 proves software + simulation only.
