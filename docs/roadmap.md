# Roadmap

Current state: phone-side software with a simulated device, tested in
simulation. No hardware exists yet.

1. **Real-audio prototype** — phone/computer microphone and speaker,
   real AI key, measure the full voice loop end to end.
2. **Hardware prototype (~12 mm first)** — build both visible pieces,
   then measure battery runtime, heat, comfort, sound leakage, and
   intelligibility. Only shrink toward the 8 mm target after those
   measurements exist.
3. **Wake word + dialect STT** — on-device acoustic wake word for
   "beru" and a Tunisian-dialect speech-to-text evaluation with real
   recordings in quiet and noise.
4. **Security/reliability** — bonding and encryption verified on real
   units, reconnect behaviour, one-hour stability run.
5. **Refinement** — form-factor decision from measurements (earlobe
   speaker vs tragus clip vs bone conduction), then product polish.

Targets such as 95% wake accuracy or under-3-second responses are
goals to measure, not results.
