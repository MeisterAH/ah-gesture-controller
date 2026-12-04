"""Debounce and re-arm gesture events."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GestureTrigger:
    stability_frames: int = 5
    cooldown_seconds: float = 1.5
    release_frames: int = 3
    _positive_frames: int = 0
    _negative_frames: int = 0
    _armed: bool = True
    _last_triggered_at: float = float("-inf")

    def __post_init__(self) -> None:
        if self.stability_frames < 1:
            raise ValueError("stability_frames must be at least 1")
        if self.cooldown_seconds < 0:
            raise ValueError("cooldown_seconds cannot be negative")
        if self.release_frames < 1:
            raise ValueError("release_frames must be at least 1")

    @property
    def armed(self) -> bool:
        return self._armed

    def update(self, detected: bool, now: float) -> bool:
        """Consume one classification and return True for a single trigger edge."""
        if detected:
            self._negative_frames = 0
            self._positive_frames += 1
            if (
                self._armed
                and self._positive_frames >= self.stability_frames
                and now - self._last_triggered_at >= self.cooldown_seconds
            ):
                self._armed = False
                self._last_triggered_at = now
                return True
            return False

        self._positive_frames = 0
        self._negative_frames += 1
        if self._negative_frames >= self.release_frames:
            self._armed = True
        return False

