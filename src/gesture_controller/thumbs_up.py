"""Thumbs-up gesture classification for either hand."""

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


def _curled(hand: Sequence[Point], mcp: int, pip: int, dip: int, tip: int) -> bool:
    return (
        _angle(hand[mcp], hand[pip], hand[dip]) <= 140
        or _distance(hand[0], hand[tip]) < _distance(hand[0], hand[pip]) * 1.08
    )


def is_thumbs_up(hand: Sequence[Point]) -> bool:
    """Return True for an upward thumb with the other fingers folded."""
    if len(hand) != 21:
        return False

    palm_size = max(
        _distance(hand[0], hand[9]),
        _distance(hand[5], hand[17]),
        0.01,
    )
    thumb_dx = hand[4].x - hand[2].x
    thumb_dy = hand[4].y - hand[2].y
    thumb_up = (
        thumb_dy <= -palm_size * 0.35
        and -thumb_dy >= abs(thumb_dx) * 0.8
        and _angle(hand[2], hand[3], hand[4]) >= 130
    )
    fingers_folded = all(
        _curled(hand, *finger)
        for finger in (
            (5, 6, 7, 8),
            (9, 10, 11, 12),
            (13, 14, 15, 16),
            (17, 18, 19, 20),
        )
    )
    return thumb_up and fingers_folded


def both_thumbs_up(hands: Sequence[Sequence[Point]]) -> bool:
    """Return True only when exactly two visible hands both show thumbs up."""
    return len(hands) == 2 and all(is_thumbs_up(hand) for hand in hands)
