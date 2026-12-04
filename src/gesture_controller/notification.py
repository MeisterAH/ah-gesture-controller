"""GNOME-compatible desktop notifications through notify-send."""

from __future__ import annotations

import logging
import shutil
import subprocess
import threading

LOGGER = logging.getLogger(__name__)


class DesktopNotifier:
    def __init__(self, expire_time_ms: int = 1200) -> None:
        self._warned_missing = False
        self.expire_time_ms = expire_time_ms

    def send(self, message: str) -> bool:
        executable = shutil.which("notify-send")
        if executable is None:
            if not self._warned_missing:
                LOGGER.warning(
                    "notify-send fehlt; Benachrichtigungen installieren mit "
                    "`sudo apt install libnotify-bin`"
                )
                self._warned_missing = True
            return False
        try:
            completed = subprocess.run(
                [
                    executable,
                    "--app-name",
                    "AH Gesture Controller",
                    "--icon",
                    "multimedia-player",
                    "--urgency",
                    "normal",
                    "--expire-time",
                    str(self.expire_time_ms),
                    "--print-id",
                    "Gestensteuerung",
                    message,
                ],
                check=False,
                capture_output=True,
                timeout=3,
            )
            notification_id = (completed.stdout or "").strip()
            if notification_id.isdigit():
                timer = threading.Timer(
                    self.expire_time_ms / 1000,
                    self._close,
                    args=(notification_id,),
                )
                timer.daemon = True
                timer.start()
            return True
        except (OSError, subprocess.TimeoutExpired) as exc:
            LOGGER.warning("Desktop-Benachrichtigung fehlgeschlagen: %s", exc)
            return False

    @staticmethod
    def _close(notification_id: str) -> None:
        gdbus = shutil.which("gdbus")
        if gdbus is None:
            return
        try:
            subprocess.run(
                [
                    gdbus,
                    "call",
                    "--session",
                    "--dest",
                    "org.freedesktop.Notifications",
                    "--object-path",
                    "/org/freedesktop/Notifications",
                    "--method",
                    "org.freedesktop.Notifications.CloseNotification",
                    notification_id,
                ],
                check=False,
                capture_output=True,
                timeout=2,
            )
        except (OSError, subprocess.TimeoutExpired):
            pass
