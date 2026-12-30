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
from app.security import PrivacySettings
from app.tts import TextToSpeech
from app.voiceprint import Voiceprint, default_profile_path
from app.wake_word import WakeWordDetector


def build_assistant(with_device=False, config=None, push_to_talk=False,
                    private_mode=False):
    config = config or Config.from_env()
    get_logger("smart_voice_earring", config.log_level)
    device = None
    if with_device:
        sim = SimulatedDevice()
        sim.connect_with_retry(
            max_attempts=config.reconnect_max_attempts,
            base_delay_s=config.reconnect_base_delay_s)
        device = BluetoothManager(
            SimulatedTransport(sim),
            max_attempts=config.reconnect_max_attempts,
            base_delay_s=config.reconnect_base_delay_s)
    return Assistant(
        AIEngine(config), tts=TextToSpeech(), device=device,
        voiceprint=Voiceprint.load(default_profile_path()),
        wake=WakeWordDetector(enabled=config.wake_enabled,
                              push_to_talk=push_to_talk),
        privacy=PrivacySettings(keep_history=config.keep_history,
                                private_mode=private_mode))


def run_text(assistant):
    print('Text mode. Type "beru" to wake, ask, "end" to stop, Ctrl-D to quit.')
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


def run_voice(assistant, config=None):
    from app.audio import AudioError, MicrophoneInput
    from app.stt import STTError, SpeechToText
    try:
        mic = MicrophoneInput()
    except AudioError as e:
        print("(%s; falling back to text)" % e)
        return False
    if assistant.privacy.private_mode:
        print("(private mode is on: microphone stays off)")
        return False
    stt = SpeechToText(config or Config.from_env())
    print('Voice mode. Say "beru" to wake, "end" to stop.')
    print("Note: optional live speech-to-text sends captured audio to "
          "Google for transcription, including phrases before the wake "
          "word. Use --text or --private-mode if that is not acceptable.")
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
    parser.add_argument("--push-to-talk", action="store_true",
                        help="treat each utterance as a question, no wake "
                             "word needed")
    parser.add_argument("--private-mode", action="store_true",
                        help="start with the microphone hard-off")
    args = parser.parse_args(argv)
    try:
        config = Config.from_env()
    except ValueError as e:
        parser.error("bad configuration: %s" % e)
    assistant = build_assistant(with_device=args.sim_device or args.demo,
                                config=config,
                                push_to_talk=args.push_to_talk,
                                private_mode=args.private_mode)
    try:
        if args.web:
            from app.web_ui import serve
            serve(assistant)
        elif args.demo:
            run_demo(assistant)
        elif args.text or not run_voice(assistant, config):
            run_text(assistant)
    except KeyboardInterrupt:
        print("\nStopped.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
