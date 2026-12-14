# Beru — Python version

The same smart voice earring codes, in Python: an 8mm ear ruby speaker,
an external lip stud microphone, and a phone/computer brain. Say
**"beru"** / **"بيرو"** to wake, **"end"** to stop. Voice only, no camera.

## Files

| File | What it is |
|---|---|
| `beru_phone.py` | Phone/computer brain: wake word, stop word, voiceprint enrollment (simple pitch/energy profile in `voiceprint.json`), example answers |
| `beru_protocol.py` | Shared BLE protocol constants, states, packet encode/decode — matches `../earring/PROTOCOL.md` |
| `firmware_ear_ruby.py` | CircuitPython-style ear ruby: BLE speaker + battery |
| `firmware_lip_mic.py` | CircuitPython-style lip mic: PDM microphone streaming to the phone |
| `test_beru.py` | Stdlib unit tests for packets and wake/end logic |

## Run it

Text mode needs only Python 3 standard library:

```bash
python3 beru_phone.py --text
# type: beru  ->  ask a question  ->  end
```

Voice mode (optional packages + microphone):

```bash
pip install SpeechRecognition pyttsx3   # plus a mic backend, e.g. PyAudio
python3 beru_phone.py
python3 beru_phone.py --enroll          # enroll voiceprint profile
```

Tests:

```bash
python3 -m unittest test_beru -v
```

## Firmware on hardware

Copy `beru_protocol.py` plus one firmware file (renamed `code.py`) to a
CircuitPython BLE board such as an nRF52840, with the Adafruit BLE
library installed. Ear ruby also needs a bone-conduction transducer and
amplifier; lip mic needs a PDM MEMS microphone.

## Honest limits

- Firmware is a complete starting point but **untested on hardware**;
  pins, microphone gain, VAD threshold, and battery curve need tuning.
- At 8mm with a 20–30 mAh cell, battery life is roughly **1–2 hours**.
- The voiceprint is a simple pitch/energy profile, not bank-grade
  security — a voice recording can fool it.
- Answers in `beru_phone.py` are examples; connect a real AI service
  for full answers. Prototype BLE uses short UUIDs and raw PCM; a
  product needs bonding/encryption and a codec such as LC3 or Opus.
