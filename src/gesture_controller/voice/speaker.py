"""Local German text-to-speech through Piper."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
import wave

import numpy as np


DEFAULT_VOICE = "de_DE-karlsson-low"
DEFAULT_SPEED = 1.18


class LocalSpeaker:
    def __init__(
        self,
        model_path: str | Path,
        speed: float = DEFAULT_SPEED,
    ) -> None:
        try:
            from piper import PiperVoice, SynthesisConfig
        except ImportError as exc:
            raise RuntimeError(
                "Piper fehlt. Installieren: pip install -e '.[voice]'"
            ) from exc
        path = Path(model_path)
        if not path.is_file():
            raise RuntimeError(
                f"TTS-Modell fehlt: {path}. Zuerst voice-agent "
                "--download-models ausführen."
            )
        if speed <= 0:
            raise ValueError("Die TTS-Geschwindigkeit muss größer als 0 sein")
        self.voice = PiperVoice.load(str(path))
        # Piper uses length_scale: smaller values speak faster. The CLI uses
        # the more intuitive factor where 1.18 means 18 percent faster.
        self.synthesis_config = SynthesisConfig(length_scale=1.0 / speed)

    def speak(self, text: str) -> None:
        import sounddevice as sd

        output = BytesIO()
        with wave.open(output, "wb") as wav_file:
            self.voice.synthesize_wav(
                text,
                wav_file,
                syn_config=self.synthesis_config,
            )
        output.seek(0)
        with wave.open(output, "rb") as wav_file:
            sample_rate = wav_file.getframerate()
            channels = wav_file.getnchannels()
            samples = np.frombuffer(
                wav_file.readframes(wav_file.getnframes()),
                dtype=np.int16,
            )
        if channels > 1:
            samples = samples.reshape(-1, channels)
        sd.play(samples, sample_rate, blocking=True)
