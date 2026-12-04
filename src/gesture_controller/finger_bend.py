"""Open-hand to bent-fingers workspace gesture."""

from __future__ import annotations

from dataclasses import dataclass, field
from math import acos, degrees, sqrt
from typing import Protocol, Sequence


class Point(Protocol):
    x: float
    y: float


def _distance(a: Point, b: Point) -> float:
    return sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2)


def _angle(a: Point, vertex: Point, c: Point) -> float:
    first = (a.x - vertex.x, a.y - vertex.y)
    second = (c.x - vertex.x, c.y - vertex.y)
    denominator = sqrt(first[0] ** 2 + first[1] ** 2) * sqrt(
        second[0] ** 2 + second[1] ** 2
    )
    if denominator == 0:
        return 0.0
    cosine = max(
        -1.0,
        min(1.0, (first[0] * second[0] + first[1] * second[1]) / denominator),
    )
    return degrees(acos(cosine))


FINGERS = (
    (5, 6, 7, 8),
    (9, 10, 11, 12),
    (13, 14, 15, 16),
    (17, 18, 19, 20),
)


def _straight(hand: Sequence[Point], mcp: int, pip: int, dip: int, tip: int) -> bool:
    return (
        _angle(hand[mcp], hand[pip], hand[dip]) >= 150
        and _angle(hand[pip], hand[dip], hand[tip]) >= 140
        and _distance(hand[0], hand[tip]) > _distance(hand[0], hand[pip]) * 1.08
    )


def _bent_roughly_right_angle(
    hand: Sequence[Point], mcp: int, pip: int, dip: int, tip: int
) -> bool:
    pip_angle = _angle(hand[mcp], hand[pip], hand[dip])
    return (
        50 <= pip_angle <= 130
        and _distance(hand[mcp], hand[tip])
        <= _distance(hand[mcp], hand[pip]) * 1.65
    )


def _palm_center(hand: Sequence[Point]) -> tuple[float, float]:
    indices = (0, 5, 9, 13, 17)
    return (
        sum(hand[index].x for index in indices) / len(indices),
        sum(hand[index].y for index in indices) / len(indices),
    )


@dataclass
class _HandState:
    open_frames: int = 0
    armed_at: float | None = None
    palm_at_arm: tuple[float, float] | None = None
    last_seen_at: float | None = None


@dataclass
class FingerBendDetector:
    required_open_frames: int = 2
    maximum_bend_seconds: float = 1.5
    maximum_palm_movement: float = 0.16
    missing_hand_grace_seconds: float = 0.35
    cooldown_seconds: float = 0.9
    _states: dict[str, _HandState] = field(
        default_factory=lambda: {"left": _HandState(), "right": _HandState()}
    )
    _last_triggered_at: float = float("-inf")

    def update(
        self,
        hands: Sequence[Sequence[Point]],
        handedness: Sequence[str | None],
        now: float,
    ) -> str | None:
        visible: set[str] = set()
        for index, hand in enumerate(hands):
            if len(hand) != 21 or index >= len(handedness) or not handedness[index]:
                continue
            hand_name = handedness[index].casefold()
            if hand_name not in self._states:
                continue
            visible.add(hand_name)
            state = self._states[hand_name]
            state.last_seen_at = now
            palm = _palm_center(hand)

            if all(_straight(hand, *finger) for finger in FINGERS):
                state.open_frames += 1
                if state.open_frames >= self.required_open_frames:
                    state.armed_at = now
                    state.palm_at_arm = palm
                continue

            bent_fingers = sum(
                _bent_roughly_right_angle(hand, *finger) for finger in FINGERS
            )
            # One fingertip is frequently hidden while curling toward the
            # camera. Three clearly bent fingers are sufficient after the
            # required open-hand start.
            bent = bent_fingers >= 3
            if (
                bent
                and state.armed_at is not None
                and state.palm_at_arm is not None
                and now - state.armed_at <= self.maximum_bend_seconds
                and sqrt(
                    (palm[0] - state.palm_at_arm[0]) ** 2
                    + (palm[1] - state.palm_at_arm[1]) ** 2
                )
                <= self.maximum_palm_movement
                and now - self._last_triggered_at >= self.cooldown_seconds
            ):
                self._reset()
                self._last_triggered_at = now
                return "next" if hand_name == "right" else "previous"

            if (
                state.armed_at is not None
                and now - state.armed_at > self.maximum_bend_seconds
            ):
                self._states[hand_name] = _HandState()

        for hand_name in self._states.keys() - visible:
            state = self._states[hand_name]
            if (
                state.last_seen_at is None
                or now - state.last_seen_at > self.missing_hand_grace_seconds
            ):
                self._states[hand_name] = _HandState()
        return None

    def _reset(self) -> None:
        self._states = {"left": _HandState(), "right": _HandState()}
