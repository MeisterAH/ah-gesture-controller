"""Cross-hand pistol gestures for previous/next track selection."""

from __future__ import annotations

from dataclasses import dataclass
from math import acos, degrees, sqrt
from typing import Protocol, Sequence


class Point(Protocol):
    x: float
    y: float


@dataclass(frozen=True)
class GestureResult:
    matched: bool
    label: str
    direction_score: float = 0.0
    action: str | None = None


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


def classify_track_pistol(
    hand: Sequence[Point], handedness: str | None
) -> GestureResult:
    """Recognize left→right as next and right→left as previous."""
    if len(hand) != 21:
        return GestureResult(False, "Keine vollständige Hand")
    if not handedness or handedness.casefold() not in {"left", "right"}:
        return GestureResult(False, "Handseite nicht erkannt")

    palm_size = max(_distance(hand[0], hand[9]), _distance(hand[5], hand[17]), 0.01)
    index_extended = _extended(hand, 5, 6, 7, 8)
    fingers_curled = all(
        _curled(hand, *finger)
        for finger in ((9, 10, 11, 12), (13, 14, 15, 16), (17, 18, 19, 20))
    )
    thumb_open = (
        _angle(hand[2], hand[3], hand[4]) >= 120
        and _distance(hand[4], hand[5]) >= palm_size * 0.32
    )

    image_dx = hand[8].x - hand[5].x
    dy = hand[8].y - hand[5].y
    physical_dx = -image_dx
    horizontal = (
        abs(physical_dx) >= palm_size * 0.45
        and abs(physical_dx) >= abs(dy) * 0.95
    )
    direction = None
    if horizontal:
        direction = "right" if physical_dx > 0 else "left"

    hand_name = handedness.casefold()
    action = None
    if hand_name == "left" and direction == "right":
        action = "next"
    elif hand_name == "right" and direction == "left":
        action = "previous"

    shape_matches = index_extended and fingers_curled and thumb_open
    matched = shape_matches and action is not None
    if matched and action == "next":
        label = "Linke Pistole rechts"
    elif matched:
        label = "Rechte Pistole links"
    elif not index_extended:
        label = "Zeigefinger nicht ausgestreckt"
    elif not fingers_curled:
        label = "Andere Finger nicht eingeklappt"
    elif not thumb_open:
        label = "Daumen nicht abgespreizt"
    elif direction is None:
        label = "Pistole nicht deutlich horizontal"
    elif hand_name == "left":
        label = "Linke Pistole muss nach rechts zeigen"
    else:
        label = "Rechte Pistole muss nach links zeigen"

    score = min(1.0, abs(physical_dx) / palm_size) if direction else 0.0
    return GestureResult(matched, label, score, action if matched else None)

