"""GNOME workspace switching on X11."""

from __future__ import annotations

import os
import shutil
import subprocess


class WorkspaceError(RuntimeError):
    pass


class WorkspaceController:
    def switch(self, direction: str) -> bool:
        if direction not in {"next", "previous"}:
            raise ValueError(f"Ungültige Workspace-Richtung: {direction}")
        if os.environ.get("XDG_SESSION_TYPE", "").casefold() == "wayland":
            raise WorkspaceError(
                "Workspace-Steuerung per xdotool benötigt eine GNOME-X11-Sitzung"
            )
        executable = shutil.which("xdotool")
        if executable is None:
            raise WorkspaceError(
                "xdotool fehlt. Installieren: sudo apt install xdotool"
            )
        key = "ctrl+alt+Right" if direction == "next" else "ctrl+alt+Left"
        try:
            current = int(
                self._run([executable, "get_desktop"]).strip()
            )
            count = int(
                self._run([executable, "get_num_desktops"]).strip()
            )
            if direction == "previous" and current <= 0:
                return False
            if direction == "next" and current >= count - 1:
                return False
            subprocess.run(
                [executable, "key", "--clearmodifiers", key],
                check=True,
                capture_output=True,
                text=True,
                timeout=5,
            )
            return True
        except ValueError as exc:
            raise WorkspaceError(
                "Aktueller GNOME-Workspace konnte nicht ermittelt werden"
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise WorkspaceError("Workspace-Wechsel hat nicht rechtzeitig reagiert") from exc
        except subprocess.CalledProcessError as exc:
            message = (exc.stderr or exc.stdout).strip()
            raise WorkspaceError(message or "Workspace-Wechsel fehlgeschlagen") from exc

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
            raise WorkspaceError(
                "Workspace-Status hat nicht rechtzeitig reagiert"
            ) from exc
        except subprocess.CalledProcessError as exc:
            message = (exc.stderr or exc.stdout).strip()
            raise WorkspaceError(
                message or "Workspace-Status konnte nicht gelesen werden"
            ) from exc
