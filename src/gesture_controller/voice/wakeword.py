"""Jarvis wake-word wrapper."""

from __future__ import annotations

from pathlib import Path
import numpy as np


def download_wake_models() -> None:
    import openwakeword

    openwakeword.utils.download_models()


class JarvisWakeWord:
    def __init__(self, threshold: float = 0.5) -> None:
        try:
            from openwakeword.model import Model
        except ImportError as exc:
            raise RuntimeError(
                "openWakeWord fehlt. Installieren: pip install -e '.[voice]'"
            ) from exc
        self.model = Model(vad_threshold=0.35)
        self.threshold = threshold

    def detected(self, samples: np.ndarray) -> bool:
        predictions = self.model.predict(samples)
        return any(
            "jarvis" in name.casefold() and float(score) >= self.threshold
            for name, score in predictions.items()
        )

    def reset(self) -> None:
        reset = getattr(self.model, "reset", None)
        if callable(reset):
            reset()

