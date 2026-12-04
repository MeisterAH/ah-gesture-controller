"""Locate and download the MediaPipe hand-landmarker model."""

from __future__ import annotations

from pathlib import Path
from urllib.request import urlopen

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)


def default_model_path() -> Path:
    return Path(__file__).resolve().parents[2] / "models" / "hand_landmarker.task"


def download_model(destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(".download")
    try:
        with urlopen(MODEL_URL, timeout=60) as response, temporary.open("wb") as output:
            while chunk := response.read(1024 * 1024):
                output.write(chunk)
        if temporary.stat().st_size < 1_000_000:
            raise RuntimeError("Die heruntergeladene Modelldatei ist unerwartet klein")
        temporary.replace(destination)
    finally:
        if temporary.exists():
            temporary.unlink()

