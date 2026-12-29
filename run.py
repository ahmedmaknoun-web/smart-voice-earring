#!/usr/bin/env python3
"""Smart Voice Earring v3 entry point.

  python3 run.py --text     text loop (stdlib only)
  python3 run.py --demo     scripted loop with simulated device
  python3 run.py            voice if optional packages + mic exist, else text

Real AI: set AI_API_KEY (and optionally AI_MODEL / AI_BASE_URL) in the
environment. Never put the key in code or commit it.
"""
import argparse
import sys

from app.ai import AIEngine
from app.assistant import Assistant
from app.config import Config
from app.bluetooth_manager import BluetoothManager, SimulatedTransport
from app.device import SimulatedDevice
from app.logging_setup import get_logger
from app.tts import TextToSpeech
from app.voiceprint import Voiceprint, default_profile_path


def build_assistant(with_device=False):
    config = Config.from_env()
    get_logger("beru", config.log_level)
    device = None
    if with_device:
        sim = SimulatedDevice(); sim.connect_with_retry()
        device = BluetoothManager(SimulatedTransport(sim))
    return Assistant(AIEngine(config), tts=TextToSpeech(), device=device,
                     voiceprint=Voiceprint.load(default_profile_path()))


def run_text(assistant):
    print('Beru text mode. Type "beru" to wake, ask, "end" to stop, Ctrl-D to quit.')
    print("AI configured:", assistant.status()["ai_configured"])
    for line in sys.stdin:
        assistant.handle_text(line)


def run_demo(assistant):
    assistant.wake.cooldown_s = 0  # scripted demo, no real-time pause
    for line in ["hello", "beru", "شنو الوقت توّا؟", "beru",
                 "who are you?", "end"]:
        print("you:", line)
        assistant.handle_text(line)
    print("status:", assistant.status())


def run_voice(assistant):
    from app.audio import AudioError, MicrophoneInput
    from app.stt import STTError, SpeechToText
    try:
        mic = MicrophoneInput()
    except AudioError as e:
        print("(%s; falling back to text)" % e)
        return False
    stt = SpeechToText(Config.from_env())
    print('Beru voice mode. Say "beru" to wake, "end" to stop. Mic indicator in status.')
    while True:
        try:
            audio = mic.listen()
            text, lang = stt.transcribe_audio(audio)
        except (AudioError, STTError) as e:
            print("(not heard:", e, ")")
            continue
        print("you [%s]: %s" % (lang, text))
        assistant.handle_text(text)
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description="Smart Voice Earring v3")
    parser.add_argument("--text", action="store_true")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--web", action="store_true", help="phone dashboard PWA")
    parser.add_argument("--sim-device", action="store_true",
                        help="attach simulated BLE device (battery/status)")
    args = parser.parse_args(argv)
    assistant = build_assistant(with_device=args.sim_device or args.demo)
    if args.web:
        from app.web_ui import serve
        serve(assistant)
    elif args.demo:
        run_demo(assistant)
    elif args.text or not run_voice(assistant):
        run_text(assistant)
    return 0


if __name__ == "__main__":
    sys.exit(main())
