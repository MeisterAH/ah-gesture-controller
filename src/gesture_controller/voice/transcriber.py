"""Local German speech recognition with faster-whisper."""

from __future__ import annotations

import numpy as np


class LocalTranscriber:
    def __init__(self, model_name: str = "small", device: str = "cpu") -> None:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "faster-whisper fehlt. Installieren: pip install -e '.[voice]'"
            ) from exc
        compute_type = "int8" if device == "cpu" else "float16"
        self.model = WhisperModel(
            model_name,
            device=device,
            compute_type=compute_type,
        )
        # Trigger CTranslate2's one-time graph initialization during startup,
        # not after the user's first command.
        segments, _ = self.model.transcribe(
            np.zeros(8_000, dtype=np.float32),
            language="de",
            beam_size=1,
            vad_filter=False,
            without_timestamps=True,
        )
        list(segments)

    def transcribe(self, samples: np.ndarray) -> str:
        audio = samples.astype(np.float32) / 32768.0
        segments, _ = self.model.transcribe(
            audio,
            language="de",
            beam_size=1,
            best_of=1,
            vad_filter=True,
            condition_on_previous_text=False,
            without_timestamps=True,
        )
        return " ".join(segment.text.strip() for segment in segments).strip()
