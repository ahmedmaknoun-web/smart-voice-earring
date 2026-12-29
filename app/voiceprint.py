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
    if not samples:
        return {"pitch_hz": 0.0, "energy": 0.0}
    energy = math.sqrt(sum(s * s for s in samples) / len(samples))
    best_lag, best_corr = 0, -1.0
    for lag in range(max(1, sample_rate // 400), sample_rate // 70):
        corr = sum(samples[i] * samples[i + lag]
                   for i in range(len(samples) - lag))
        if corr > best_corr:
            best_lag, best_corr = lag, corr
    pitch = sample_rate / best_lag if best_lag else 0.0
    return {"pitch_hz": round(pitch, 1), "energy": round(energy, 4)}


class Voiceprint:
    """Experimental wake-word gate. See module disclaimer."""

    def __init__(self, profile=None):
        self.profile = profile

    @classmethod
    def enroll(cls, profiles):
        usable = [p for p in profiles if p.get("pitch_hz")]
        if not usable:
            raise ValueError("no usable voice samples (pitch not detected)")
        return cls({
            "pitch_hz": round(sum(p["pitch_hz"] for p in usable) / len(usable), 1),
            "energy": round(sum(p["energy"] for p in usable) / len(usable), 4),
            "samples": len(usable),
            "experimental": True,
        })

    def matches(self, live, tolerance=0.35):
        if not self.profile or not self.profile.get("pitch_hz"):
            return True   # not enrolled: no gate (prototype convenience)
        if not live or not live.get("pitch_hz"):
            return False
        return abs(live["pitch_hz"] - self.profile["pitch_hz"]) \
            <= self.profile["pitch_hz"] * tolerance

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.profile, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls, path):
        try:
            with open(path, encoding="utf-8") as f:
                return cls(json.load(f))
        except (OSError, ValueError):
            return cls(None)


def default_profile_path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "voiceprint.json")
