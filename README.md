# Smart Voice Earring

A voice assistant concept split across two tiny pieces of jewelry and a phone. Code in Python only.

By **Ahmed Maknoun**

![8mm ear ruby design](images/design-8mm.png)

## The idea

- **Ear ruby (8mm stud)** — a small black gem-like earring with a bone-conduction speaker, Bluetooth Low Energy, and a tiny battery. Answers are heard only by the wearer.
- **Lip stud microphone** — a small external stud below the lip, outside the mouth, holding only a MEMS microphone. Being close to the voice makes speech clearer, even in noise.
- **Phone brain** — the phone in your pocket does the thinking: wake-word detection, voiceprint check, speech recognition, answers, and text-to-speech back to the ear ruby.

Say **"beru"** to wake it. It checks that the voice matches the enrolled voiceprint, listens to the question, and answers in your ear. Say **"end"** to stop and return to waiting for the wake word.

![On the face](images/on-face.png)

![On the ear](images/on-ear.png)

## Repository structure

```
python/        Python codes: phone brain + ear ruby + lip microphone
earring-only/  Earring firmware only, Python, no applications
images/        Concept design images
```

## Python codes

- `python/beru_phone.py` — phone/computer brain: wake word "beru" / "بيرو", stop word "end", voiceprint enrollment, example answers. Text mode works with the standard library only: `python3 beru_phone.py --text`
- `python/beru_protocol.py` — shared BLE protocol constants, states, and packet encode/decode.
- `python/firmware_ear_ruby.py` and `python/firmware_lip_mic.py` — CircuitPython-style firmware for the ear ruby and lip microphone.
- `python/test_beru.py` — unit tests: `python3 -m unittest test_beru -v`
- `earring-only/ear_ruby.py`, `earring-only/lip_mic.py`, `earring-only/protocol.py` — earring firmware only, no applications.

## Parts list

- nRF52840 Bluetooth Low Energy module/chip
- PDM MEMS microphone
- Bone-conduction transducer with small amplifier
- 20–30 mAh LiPo battery with charger IC
- Pogo-pin charging contacts and charging case
- Lightweight sweat-resistant enclosure, gem-like finish

## Roadmap

1. Python code prototype with wake word and voiceprint — done.
2. Hardware prototype at 12mm with available parts.
3. Custom PCB and miniaturization to the 8mm ear ruby target.
4. Charging case and final enclosure.

## Honest status

This is a concept with working Python code. The firmware is a complete starting point but is **untested on hardware** and will need bring-up tuning for pins, microphone gain, and battery curve. At 8mm, battery life is realistically **1–2 hours**. The prototype voiceprint is a simple pitch/energy profile, not bank-grade security. A product version would need BLE bonding and encryption and an audio codec such as LC3 or Opus.

No camera. Voice only. Python only.
