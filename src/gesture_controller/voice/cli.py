"""CLI for the fully local Jarvis voice agent."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
import subprocess
import sys

from ..player import PlayerController
from .actions import VoiceActions
from .speaker import DEFAULT_SPEED, DEFAULT_VOICE


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_TTS_DIR = PROJECT_ROOT / "models/piper"


def _audio_device(value: str) -> int | str:
    try:
        return int(value)
    except ValueError:
        return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Lokaler Jarvis Voice-Agent")
    parser.add_argument("--player", help="Bestimmter MPRIS-Player")
    parser.add_argument(
        "--input-device",
        type=_audio_device,
        help="PortAudio-Gerätename oder Index",
    )
    parser.add_argument("--whisper-model", default="small")
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--wake-threshold", type=float, default=0.5)
    parser.add_argument("--silence-threshold", type=float, default=350)
    parser.add_argument(
        "--command-silence",
        type=float,
        default=0.4,
        help="Stille bis Befehlsende in Sekunden (Standard: 0.4)",
    )
    parser.add_argument(
        "--speech-start-timeout",
        type=float,
        default=1.2,
        help="Wartezeit auf Sprachbeginn in Sekunden (Standard: 1.2)",
    )
    parser.add_argument(
        "--tts-voice",
        default=DEFAULT_VOICE,
        help=f"Piper-Stimme (Standard: {DEFAULT_VOICE})",
    )
    parser.add_argument(
        "--tts-model",
        type=Path,
        help="Direkter Pfad zu einem Piper-.onnx-Modell",
    )
    parser.add_argument(
        "--tts-speed",
        type=float,
        default=DEFAULT_SPEED,
        help=f"Sprechtempo als Faktor (Standard: {DEFAULT_SPEED})",
    )
    parser.add_argument(
        "--no-tts",
        action="store_true",
        help="Gesprochene Antworten deaktivieren",
    )
    parser.add_argument(
        "--download-models",
        action="store_true",
        help="Wake-Word- und Whisper-Modelle herunterladen und beenden",
    )
    parser.add_argument(
        "--list-devices",
        action="store_true",
        help="Verfügbare Mikrofone anzeigen und beenden",
    )
    parser.add_argument(
        "--log-level",
        choices=("DEBUG", "INFO", "WARNING", "ERROR"),
        default="INFO",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(message)s",
    )
    if args.list_devices:
        try:
            import sounddevice as sd
            print(sd.query_devices())
            return 0
        except Exception as exc:
            logging.error("Audiogeräte konnten nicht gelesen werden: %s", exc)
            return 1

    try:
        from .transcriber import LocalTranscriber
        from .wakeword import JarvisWakeWord, download_wake_models

        if args.download_models:
            logging.info("Lade openWakeWord-Modelle …")
            download_wake_models()
            logging.info("Lade Whisper-Modell %s …", args.whisper_model)
            LocalTranscriber(args.whisper_model, args.device)
            if not args.no_tts:
                DEFAULT_TTS_DIR.mkdir(parents=True, exist_ok=True)
                logging.info("Lade deutsche Piper-Stimme %s …", args.tts_voice)
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "piper.download_voices",
                        "--download-dir",
                        str(DEFAULT_TTS_DIR),
                        args.tts_voice,
                    ],
                    check=True,
                )
            logging.info("Voice-Modelle sind bereit")
            return 0

        from .agent import VoiceAgent
        from .speaker import LocalSpeaker

        speaker = None
        if not args.no_tts:
            tts_model = args.tts_model or (
                DEFAULT_TTS_DIR / f"{args.tts_voice}.onnx"
            )
            speaker = LocalSpeaker(tts_model, speed=args.tts_speed)

        return VoiceAgent(
            wakeword=JarvisWakeWord(args.wake_threshold),
            transcriber=LocalTranscriber(args.whisper_model, args.device),
            actions=VoiceActions(PlayerController(args.player)),
            speaker=speaker,
            input_device=args.input_device,
            silence_threshold=args.silence_threshold,
            command_silence=args.command_silence,
            speech_start_timeout=args.speech_start_timeout,
        ).run()
    except Exception as exc:
        logging.error("Voice-Agent konnte nicht starten: %s", exc)
        return 1
