"""Real-time local microphone loop for Jarvis."""

from __future__ import annotations

import logging
from queue import Empty, Queue
from threading import Event
import time

import numpy as np

from ..notification import DesktopNotifier
from ..player import PlayerError
from .actions import ActionError, VoiceActions
from .intents import IntentName, parse_intent
from .transcriber import LocalTranscriber
from .wakeword import JarvisWakeWord

LOGGER = logging.getLogger(__name__)


class VoiceAgent:
    sample_rate = 16_000
    block_size = 1_280  # 80 ms, openWakeWord's low-latency frame size

    def __init__(
        self,
        wakeword: JarvisWakeWord,
        transcriber: LocalTranscriber,
        actions: VoiceActions,
        notifier: DesktopNotifier | None = None,
        speaker=None,
        input_device: int | str | None = None,
        silence_threshold: float = 350,
        command_silence: float = 0.4,
        speech_start_timeout: float = 1.2,
    ) -> None:
        self.wakeword = wakeword
        self.transcriber = transcriber
        self.actions = actions
        self.notifier = notifier or DesktopNotifier()
        self.speaker = speaker
        self.input_device = input_device
        self.silence_threshold = silence_threshold
        self.command_silence = command_silence
        self.speech_start_timeout = speech_start_timeout
        self.audio_queue: Queue[np.ndarray] = Queue(maxsize=100)
        self.accept_audio = Event()
        self.accept_audio.set()

    def run(self) -> int:
        try:
            import sounddevice as sd
        except ImportError:
            LOGGER.error(
                "sounddevice fehlt. Installieren: python -m pip install -e '.[voice]'"
            )
            return 2

        def callback(indata, _frames, _time_info, status) -> None:
            if status:
                LOGGER.debug("Audio: %s", status)
            if not self.accept_audio.is_set():
                return
            try:
                self.audio_queue.put_nowait(indata[:, 0].copy())
            except Exception:
                pass

        LOGGER.info("Jarvis wartet auf das Aktivierungswort „Hey Jarvis“ …")
        try:
            with sd.InputStream(
                samplerate=self.sample_rate,
                blocksize=self.block_size,
                channels=1,
                dtype="int16",
                device=self.input_device,
                callback=callback,
            ):
                while True:
                    frame = self.audio_queue.get()
                    if not self.wakeword.detected(frame):
                        continue
                    LOGGER.info("Aktiviert – ich höre zu")
                    self.notifier.send("Jarvis hört zu …")
                    print("\a", end="", flush=True)
                    command_audio = self._record_command()
                    # Do not let transcription or Jarvis' own voice fill the
                    # wake-word queue. This also guarantees reliable rearming.
                    self.accept_audio.clear()
                    try:
                        self._handle(command_audio)
                    finally:
                        self._drain_queue()
                        self.wakeword.reset()
                        self.accept_audio.set()
                        LOGGER.info("Bereit – warte wieder auf „Hey Jarvis“")
        except KeyboardInterrupt:
            LOGGER.info("Voice-Agent beendet")
            return 0
        except Exception as exc:
            LOGGER.error("Audio-/Voice-Agent-Fehler: %s", exc)
            return 1

    def _record_command(self) -> np.ndarray:
        frames: list[np.ndarray] = []
        speech_started = False
        silent_seconds = 0.0
        started_at = time.monotonic()
        while time.monotonic() - started_at < 8:
            try:
                frame = self.audio_queue.get(timeout=1)
            except Empty:
                break
            frames.append(frame)
            rms = float(np.sqrt(np.mean(frame.astype(np.float32) ** 2)))
            if rms >= self.silence_threshold:
                speech_started = True
                silent_seconds = 0.0
            elif speech_started:
                silent_seconds += len(frame) / self.sample_rate
                if silent_seconds >= self.command_silence:
                    break
            elif time.monotonic() - started_at >= self.speech_start_timeout:
                break
        return np.concatenate(frames) if frames else np.empty(0, dtype=np.int16)

    def _handle(self, samples: np.ndarray) -> None:
        if samples.size == 0:
            self._respond("Keinen Befehl gehört", "Ich habe keinen Befehl gehört.")
            return
        text = self.transcriber.transcribe(samples)
        LOGGER.info("Erkannt: %s", text or "—")
        intent = parse_intent(text)
        if intent.name == IntentName.UNKNOWN:
            self._respond(
                f"Nicht verstanden: {text or 'kein Text'}",
                "Das habe ich leider nicht verstanden.",
            )
            return
        try:
            result = self.actions.execute(intent)
            LOGGER.info(result)
            self._respond(result, result)
        except (ActionError, PlayerError) as exc:
            LOGGER.error("Befehl fehlgeschlagen: %s", exc)
            self._respond(
                f"Fehler: {exc}",
                "Der Befehl konnte nicht ausgeführt werden.",
            )

    def _respond(self, notification: str, speech: str) -> None:
        self.notifier.send(notification)
        if self.speaker is not None:
            try:
                self.speaker.speak(speech)
            except Exception as exc:
                LOGGER.warning("Sprachausgabe fehlgeschlagen: %s", exc)

    def _drain_queue(self) -> None:
        while True:
            try:
                self.audio_queue.get_nowait()
            except Empty:
                return
