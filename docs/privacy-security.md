# Privacy & Security
- Mic indicator always visible; private mode hard-blocks processing/sending.
- Audio never stored by default; history optional and deletable in dashboard.
- API keys only via environment variables; log redaction helper provided.
- BLE: OS bonding + encryption required; paired-device allowlist; verify
  device identity before voice data. Encryption on air is the BLE stack's
  job and must be tested on hardware — not claimed here.
- Voiceprint is experimental gating only, NEVER authentication.
