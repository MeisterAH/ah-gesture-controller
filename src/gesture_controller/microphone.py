"""Mute the default microphone through PipeWire or PulseAudio."""

from __future__ import annotations

import shutil
import subprocess


class MicrophoneError(RuntimeError):
    pass


class MicrophoneController:
    def toggle_mute(self) -> bool:
        """Toggle all relevant inputs and return True when now muted."""
        wpctl = shutil.which("wpctl")
        pactl = shutil.which("pactl")
        if wpctl:
            status = self._run([wpctl, "get-volume", "@DEFAULT_AUDIO_SOURCE@"])
            currently_muted = "[MUTED]" in status.upper()
        elif pactl:
            status = self._run([pactl, "get-source-mute", "@DEFAULT_SOURCE@"])
            currently_muted = status.strip().casefold().endswith("yes")
        else:
            raise MicrophoneError(
                "Weder wpctl noch pactl gefunden; PipeWire/PulseAudio-Werkzeuge fehlen"
            )

        target_muted = not currently_muted
        if not self._set_muted(target_muted, wpctl, pactl):
            raise MicrophoneError(
                "Der neue Mikrofonstatus konnte nicht bestätigt werden"
            )
        return target_muted

    def mute(self) -> bool:
        """Mute the default input and every active recording stream."""
        wpctl = shutil.which("wpctl")
        pactl = shutil.which("pactl")
        if not wpctl and not pactl:
            raise MicrophoneError(
                "Weder wpctl noch pactl gefunden; PipeWire/PulseAudio-Werkzeuge fehlen"
            )
        return self._set_muted(True, wpctl, pactl)

    def _set_muted(
        self, muted: bool, wpctl: str | None, pactl: str | None
    ) -> bool:
        verified: list[bool] = []
        value = "1" if muted else "0"
        if wpctl:
            self._run([wpctl, "set-mute", "@DEFAULT_AUDIO_SOURCE@", value])
            status = self._run([wpctl, "get-volume", "@DEFAULT_AUDIO_SOURCE@"])
            verified.append(("[MUTED]" in status.upper()) is muted)

        if pactl:
            if not wpctl:
                self._run([pactl, "set-source-mute", "@DEFAULT_SOURCE@", value])
                status = self._run([pactl, "get-source-mute", "@DEFAULT_SOURCE@"])
                is_muted = status.strip().casefold().endswith("yes")
                verified.append(is_muted is muted)

            # Applications such as Discord may capture through a dedicated
            # source-output. Muting those streams covers a non-default mic
            # selected inside the application as well.
            source_outputs = self._run([pactl, "list", "short", "source-outputs"])
            for line in source_outputs.splitlines():
                fields = line.split()
                if not fields or not fields[0].isdigit():
                    continue
                stream_id = fields[0]
                self._run([pactl, "set-source-output-mute", stream_id, value])
                # PulseAudio 16 supports setting source-output mute but has no
                # matching get-source-output-mute command. A successful
                # set-command is therefore the compatible confirmation; the
                # default source itself is still queried explicitly above.
                verified.append(True)
        return bool(verified) and all(verified)

    @staticmethod
    def _run(command: list[str]) -> str:
        try:
            completed = subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True,
                timeout=5,
            )
            return completed.stdout
        except subprocess.TimeoutExpired as exc:
            raise MicrophoneError(
                "Die Mikrofonsteuerung hat nicht rechtzeitig geantwortet"
            ) from exc
        except subprocess.CalledProcessError as exc:
            message = (exc.stderr or exc.stdout).strip()
            raise MicrophoneError(
                message or "Das Standardmikrofon konnte nicht gesteuert werden"
            ) from exc
