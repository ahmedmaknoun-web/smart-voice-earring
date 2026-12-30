# Contributing

Thanks for your interest in Smart Voice Earring.

## Ground rules

- **Honest labelling.** This is a visible, no-camera concept with no
  hardware built yet. In every change, clearly separate what is
  simulated, what is code-ready but untested, and what has actually
  been measured on hardware. Do not add size, battery, privacy, or
  accuracy claims without measurements to back them.
- **No secrets.** API keys come from environment variables only. Never
  commit a real key, a voiceprint profile, or personal recordings.
- **Privacy first.** The microphone state must stay visible to the
  user, private mode must remain a hard off, and audio must not be
  stored by default. Voiceprint gating is experimental and must never
  be presented as authentication.

## Development

Core code and tests use only the Python standard library (3.10+).

```bash
python3 run.py --demo                    # scripted simulated loop
python3 -m unittest discover -s tests -v # full test suite
```

Optional live voice / real BLE packages are listed in
`requirements-optional.txt`; the test suite must keep passing without
them.

## Pull requests

- Add or update tests for behaviour changes.
- Keep the README status table accurate if your change moves an area
  between simulated, code-ready, and hardware-verified.
- Small, focused changes are easier to review than large rewrites.
