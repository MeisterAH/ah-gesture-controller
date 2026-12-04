"""Command line interface."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .app import GestureControllerApp
from .model import default_model_path, download_model
from .player import PlayerController
from .trigger import GestureTrigger

DEFAULT_STREAM = "/dev/video0"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Steuert Titel mit zwei gerichteten Pistolenhand-Gesten."
    )
    parser.add_argument(
        "--stream-url",
        default=DEFAULT_STREAM,
        help="Kameragerät oder Video-URL (Standard: /dev/video0)",
    )
    parser.add_argument(
        "--mirror",
        action=argparse.BooleanOptionalAction,
        default=None,
        help="Bild horizontal spiegeln (bei lokalen Webcams standardmäßig aktiv)",
    )
    parser.add_argument("--headless", action="store_true", help="Ohne Vorschaufenster")
    parser.add_argument(
        "--preview-width",
        type=int,
        default=1280,
        help="Breite des Vorschaufensters (Standard: 1280)",
    )
    parser.add_argument(
        "--preview-height",
        type=int,
        default=720,
        help="Höhe des Vorschaufensters (Standard: 720)",
    )
    parser.add_argument(
        "--inference-width",
        type=int,
        default=640,
        help="Analysebreite für MediaPipe (Standard: 640; kleiner ist schneller)",
    )
    parser.add_argument("--player", help="MPRIS-Playername für playerctl")
    parser.add_argument("--stability-frames", type=int, default=3)
    parser.add_argument("--cooldown", type=float, default=1.5, metavar="SECONDS")
    parser.add_argument("--model", type=Path, default=default_model_path())
    parser.add_argument(
        "--download-model",
        action="store_true",
        help="MediaPipe-Modell herunterladen und danach beenden",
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
    if args.download_model:
        try:
            download_model(args.model)
        except Exception as exc:
            logging.error("Modelldownload fehlgeschlagen: %s", exc)
            return 1
        logging.info("Modell gespeichert: %s", args.model)
        return 0

    try:
        if args.preview_width < 320 or args.preview_height < 240:
            build_parser().error(
                "Das Vorschaufenster muss mindestens 320x240 Pixel groß sein"
            )
        if args.inference_width < 320:
            build_parser().error("Die Analysebreite muss mindestens 320 Pixel betragen")
        trigger = GestureTrigger(
            stability_frames=args.stability_frames,
            cooldown_seconds=args.cooldown,
        )
    except ValueError as exc:
        build_parser().error(str(exc))

    mirror = args.mirror
    if mirror is None:
        mirror = args.stream_url.startswith("/dev/video")

    return GestureControllerApp(
        stream_url=args.stream_url,
        model_path=args.model,
        player=PlayerController(args.player),
        trigger=trigger,
        headless=args.headless,
        mirror=mirror,
        preview_width=args.preview_width,
        preview_height=args.preview_height,
        inference_width=args.inference_width,
    ).run()
