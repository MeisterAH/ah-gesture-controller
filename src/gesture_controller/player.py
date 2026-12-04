"""MPRIS player control through playerctl."""

from __future__ import annotations

import shutil
import subprocess


class PlayerError(RuntimeError):
    pass


class PlayerController:
    def __init__(self, player: str | None = None) -> None:
        self.player = player

    def next(self) -> None:
        self._run("next")

    def previous(self) -> None:
        self._run("previous")

    def pause(self) -> None:
        self._run("pause")

    def play(self) -> None:
        self._run("play")

    def volume_up(self, step: float = 0.05) -> None:
        self._run(f"volume {step:.2f}+")

    def volume_down(self, step: float = 0.05) -> None:
        self._run(f"volume {step:.2f}-")

    def toggle_playback(self) -> str:
        """Inspect current state, then explicitly pause or play.

        Checking first prevents a notification from claiming that music was
        paused when the player was already paused or stopped.
        """
        current = self._run("status").strip().casefold()
        if current == "playing":
            self._run("pause")
            return "Paused"
        self._run("play")
        return "Playing"

    def _run(self, action: str) -> str:
        executable = shutil.which("playerctl")
        if executable is None:
            raise PlayerError(
                "playerctl wurde nicht gefunden. Installieren: sudo apt install playerctl"
            )
        command = [executable]
        if self.player:
            command.extend(["--player", self.player])
        command.extend(action.split())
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
            raise PlayerError("playerctl hat nicht rechtzeitig geantwortet") from exc
        except subprocess.CalledProcessError as exc:
            message = (exc.stderr or exc.stdout).strip()
            raise PlayerError(message or "Kein kompatibler Mediaplayer aktiv") from exc
