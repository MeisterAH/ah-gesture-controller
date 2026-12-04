"""Metal-horns hand gesture for playback toggling."""

from __future__ import annotations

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


def _extended(
    hand: Sequence[Point], mcp: int, pip: int, dip: int, tip: int
) -> bool:
    return (
        _angle(hand[mcp], hand[pip], hand[dip]) >= 150
        and _angle(hand[pip], hand[dip], hand[tip]) >= 145
        and _distance(hand[0], hand[tip]) > _distance(hand[0], hand[pip]) * 1.10
    )


def _curled(hand: Sequence[Point], mcp: int, pip: int, dip: int, tip: int) -> bool:
    return (
        _angle(hand[mcp], hand[pip], hand[dip]) <= 140
        or _distance(hand[0], hand[tip]) < _distance(hand[0], hand[pip]) * 1.08
    )


def is_rock_sign(hand: Sequence[Point]) -> bool:
    """Return True for 🤘: index and pinky extended, middle/ring folded."""
    if len(hand) != 21:
        return False
    palm_size = max(_distance(hand[0], hand[9]), _distance(hand[5], hand[17]), 0.01)
    thumb_folded = _distance(hand[4], hand[9]) <= palm_size * 1.05
    return (
        _extended(hand, 5, 6, 7, 8)
        and _curled(hand, 9, 10, 11, 12)
        and _curled(hand, 13, 14, 15, 16)
        and _extended(hand, 17, 18, 19, 20)
        and thumb_folded
    )


def any_rock_sign(hands: Sequence[Sequence[Point]]) -> bool:
    return any(is_rock_sign(hand) for hand in hands)

