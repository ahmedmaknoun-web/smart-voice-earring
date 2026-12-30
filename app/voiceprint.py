"""EXPERIMENTAL voice matching — NOT secure authentication.

Pitch/energy profile only. A recording, a similar voice, illness, or a
different microphone can fool or break it. Never use it to protect
accounts, payments, or private data. It only gates the wake word in this
prototype, and only when the user enrolled a profile.
"""
import json
import math
import os


def pitch_energy_profile(samples, sample_rate=16000):
    """Crude pitch estimate. Silence or a too-short clip returns pitch 0
    (no pitch detected) instead of a bogus value."""
    if not samples or sample_rate <= 0:
        return {"pitch_hz": 0.0, "energy": 0.0}
    energy = math.sqrt(sum(s * s for s in samples) / len(samples))
    min_lag, max_lag = max(1, sample_rate // 400), sample_rate // 70
    if energy < 0.01 or len(samples) <= max_lag:
        return {"pitch_hz": 0.0, "energy": round(energy, 4)}
    best_lag, best_corr = 0, 0.0
    for lag in range(min_lag, max_lag):
        overlap = len(samples) - lag
        corr = sum(samples[i] * samples[i + lag]
                   for i in range(overlap)) / overlap
        if corr > best_corr:
            best_lag, best_corr = lag, corr
    # Require real periodicity, not just the least-bad lag.
    if not best_lag or best_corr < 0.3 * energy * energy:
        return {"pitch_hz": 0.0, "energy": round(energy, 4)}
    return {"pitch_hz": round(sample_rate / best_lag, 1),
            "energy": round(energy, 4)}


class Voiceprint:
    """Experimental wake-word gate. See module disclaimer."""

    def __init__(self, profile=None):
        self.profile = profile

    @classmethod
    def enroll(cls, profiles):
        usable = [p for p in profiles
                  if isinstance(p, dict) and p.get("pitch_hz")]
        if not usable:
            raise ValueError("no usable voice samples (pitch not detected)")
        return cls({
            "pitch_hz": round(sum(p["pitch_hz"] for p in usable) / len(usable), 1),
            "energy": round(sum(p["energy"] for p in usable) / len(usable), 4),
            "samples": len(usable),
            "experimental": True,
        })

    def matches(self, live, tolerance=0.35):
        profile = self.profile if isinstance(self.profile, dict) else None
        if not profile or not profile.get("pitch_hz"):
            return True   # not enrolled: no gate (prototype convenience)
        if not isinstance(live, dict) or not live.get("pitch_hz"):
            return False
        try:
            enrolled = float(profile["pitch_hz"])
            heard = float(live["pitch_hz"])
        except (TypeError, ValueError):
            return False
        return abs(heard - enrolled) <= enrolled * tolerance

    def save(self, path):
        if not self.profile:
            raise ValueError("no enrolled profile to save")
        directory = os.path.dirname(os.path.abspath(path))
        os.makedirs(directory, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.profile, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path):
        try:
            with open(path, encoding="utf-8") as f:
                profile = json.load(f)
        except (OSError, ValueError):
            return cls(None)
        if not isinstance(profile, dict) or not profile.get("pitch_hz"):
            return cls(None)
        return cls(profile)


def default_profile_path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "voiceprint.json")
