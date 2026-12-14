#!/usr/bin/env python3
"""Beru phone/computer brain in Python.

Wake word "beru" / "بيرو" starts listening, stop word "end" stops.
Voiceprint enrollment stores a simple pitch/energy profile as JSON.
Answers are examples; connect a real AI service for full answers.

Run:
    python3 beru_phone.py --text      # stdlib only, type instead of speaking
    python3 beru_phone.py             # voice if speech_recognition +
                                      # pyttsx3 are installed, else text
    python3 beru_phone.py --enroll    # record/type "beru" 3 times

Honest limits: the voiceprint is a simple pitch/energy profile, not
bank-grade security (a recording can fool it). Voice mode needs a
microphone and the optional packages; text mode needs nothing.
"""

import argparse
import datetime
import json
import math
import os
import struct
import sys

from beru_protocol import BeruState, is_stop_word, is_wake_word

PROFILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "voiceprint.json")


# ---------------------------------------------------------------- voiceprint
def pitch_energy_profile(samples, sample_rate=16000):
    """Rough pitch (autocorrelation) + mean energy of mono samples."""
    if not samples:
        return {"pitch_hz": 0.0, "energy": 0.0}
    energy = math.sqrt(sum(s * s for s in samples) / len(samples))
    # Autocorrelation over the plausible voice range 70-400 Hz.
    best_lag, best_corr = 0, -1.0
    for lag in range(sample_rate // 400, sample_rate // 70):
        corr = sum(samples[i] * samples[i + lag]
                   for i in range(len(samples) - lag))
        if corr > best_corr:
            best_lag, best_corr = lag, corr
    pitch = sample_rate / best_lag if best_lag else 0.0
    return {"pitch_hz": round(pitch, 1), "energy": round(energy, 4)}


def save_voiceprint(profiles, path=PROFILE_PATH):
    avg = {
        "pitch_hz": round(sum(p["pitch_hz"] for p in profiles) / len(profiles), 1),
        "energy": round(sum(p["energy"] for p in profiles) / len(profiles), 4),
        "samples": len(profiles),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(avg, f, ensure_ascii=False, indent=2)
    return avg


def load_voiceprint(path=PROFILE_PATH):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def voiceprint_matches(profile, enrolled, tolerance=0.35):
    """True if live pitch is within tolerance of the enrolled pitch.

    No enrolled profile means no check (prototype convenience).
    """
    if not enrolled or not enrolled.get("pitch_hz"):
        return True
    if not profile or not profile.get("pitch_hz"):
        return False
    return abs(profile["pitch_hz"] - enrolled["pitch_hz"]) \
        <= enrolled["pitch_hz"] * tolerance


# ------------------------------------------------------------------- answers
def answer(question):
    """Example answers. Replace with a real AI call for full answers."""
    q = (question or "").strip().lower()
    if any(w in q for w in ("سلام", "هلو", "hello", "hi")):
        return "هلو يا صديقي، أنا معاك. شنو تحب؟"
    if any(w in q for w in ("وقت", "ساعة", "time")):
        return "الوقت توّا " + datetime.datetime.now().strftime("%H:%M")
    if any(w in q for w in ("شكون", "من انت", "who are you")):
        return "أنا beru، مساعدك الصوتي في ياقوتة الأذن."
    if any(w in q for w in ("بطارية", "battery")):
        return "بطارية الياقوتة في 8مم تخدم تقريبًا ساعة إلى ساعتين."
    return ("سمعتك تقول: " + question +
            ". هذه نسخة تجريبية، النسخة الكاملة تربطني بذكاء اصطناعي "
            "يجاوب على كل شيء.")


# --------------------------------------------------------------- state logic
class BeruBrain:
    """Wake/end state machine: IDLE -> LISTENING -> ANSWERING -> IDLE."""

    def __init__(self, enrolled=None):
        self.state = BeruState.IDLE
        self.enrolled = enrolled

    def handle(self, text, profile=None):
        """Feed one transcript; return the reply to speak, or None."""
        text = (text or "").strip()
        if not text:
            return None
        if is_stop_word(text):
            self.state = BeruState.OFF
            return "تمام، تسكرت. قول beru باش نرجع."
        if self.state in (BeruState.IDLE, BeruState.OFF):
            if is_wake_word(text):
                if not voiceprint_matches(profile, self.enrolled):
                    return None  # not the enrolled voice: stay silent
                self.state = BeruState.LISTENING
                return "نعم يا صديقي، نسمعك."
            return None
        if self.state == BeruState.LISTENING:
            self.state = BeruState.ANSWERING
            reply = answer(text)
            self.state = BeruState.IDLE
            return reply
        return None


# ------------------------------------------------------------------ text I/O
def run_text(brain):
    print('Beru text mode. Type "beru" to wake, ask, "end" to stop, '
          'Ctrl-D to quit.')
    for line in sys.stdin:
        reply = brain.handle(line)
        if reply:
            print("beru:", reply)


def enroll_text():
    profiles = []
    print('Enrollment: type "beru" three times (voice mode records pitch).')
    for i in range(3):
        input("beru (%d/3): " % (i + 1))
        # Text mode has no pitch; store a neutral profile placeholder.
        profiles.append({"pitch_hz": 0.0, "energy": 0.0})
    print("Saved:", save_voiceprint(profiles))


# ----------------------------------------------------------------- voice I/O
def run_voice(brain):
    """Optional voice mode; returns False if packages/mic unavailable."""
    try:
        import speech_recognition as sr
    except ImportError:
        return False
    try:
        import pyttsx3
        engine = pyttsx3.init()
    except Exception:
        engine = None

    def speak(text):
        print("beru:", text)
        if engine:
            engine.say(text)
            engine.runAndWait()

    recognizer = sr.Recognizer()
    try:
        mic = sr.Microphone()
    except Exception:
        return False
    print('Beru voice mode. Say "beru" to wake, "end" to stop.')
    with mic as source:
        recognizer.adjust_for_ambient_noise(source)
        while True:
            try:
                audio = recognizer.listen(source)
                text = recognizer.recognize_google(audio, language="ar-TN")
            except Exception:
                continue
            print("you:", text)
            raw = audio.get_raw_data(convert_rate=16000, convert_width=2)
            samples = [s / 32768.0 for s in
                       struct.unpack("<%dh" % (len(raw) // 2), raw)]
            reply = brain.handle(text, pitch_energy_profile(samples))
            if reply:
                speak(reply)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Beru voice assistant brain")
    parser.add_argument("--text", action="store_true",
                        help="text mode (stdlib only)")
    parser.add_argument("--enroll", action="store_true",
                        help="enroll voiceprint profile")
    args = parser.parse_args(argv)
    if args.enroll:
        enroll_text()
        return 0
    brain = BeruBrain(enrolled=load_voiceprint())
    if args.text or not run_voice(brain):
        if not args.text:
            print("(voice packages/mic unavailable, falling back to text)")
        run_text(brain)
    return 0


if __name__ == "__main__":
    sys.exit(main())
