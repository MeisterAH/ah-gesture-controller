"""Natural German intent recognition without a required command phrase."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import re
import unicodedata


class IntentName(str, Enum):
    NEXT = "next"
    PREVIOUS = "previous"
    PAUSE = "pause"
    PLAY = "play"
    VOLUME_UP = "volume_up"
    VOLUME_DOWN = "volume_down"
    GOOGLE = "google"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Intent:
    name: IntentName
    query: str | None = None


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(character for character in text if not unicodedata.combining(character))
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def _contains(text: str, phrases: tuple[str, ...]) -> bool:
    padded = f" {text} "
    return any(f" {phrase} " in padded for phrase in phrases)


def _google_query(original: str) -> str | None:
    patterns = (
        r"^(?:jarvis\s+)?(?:google|google suche)\s+(?:nach\s+)?(.+)$",
        r"^(?:jarvis\s+)?(?:suche|such)\s+(?:bei google\s+)?(?:nach\s+)?(.+)$",
        r"^(?:jarvis\s+)?(?:recherchiere|finde)\s+(.+)$",
    )
    for pattern in patterns:
        match = re.match(pattern, original.strip(), flags=re.IGNORECASE)
        if match:
            return match.group(1).strip(" \t.,!?")
    # Natural questions are searches as well; requiring the word "Google"
    # would make the assistant feel like a rigid command parser.
    if re.match(
        r"^(?:jarvis\s+)?(?:wie|was|wer|wo|wann|warum|wieso|welche|"
        r"welcher|welches|kannst du mir sagen)\b",
        original.strip(),
        flags=re.IGNORECASE,
    ):
        return re.sub(
            r"^jarvis[\s,]+",
            "",
            original.strip(),
            flags=re.IGNORECASE,
        ).strip(" \t.,!?")
    return None


def parse_intent(text: str) -> Intent:
    normalized = _normalize(text)
    if not normalized:
        return Intent(IntentName.UNKNOWN)

    query = _google_query(text)
    if query:
        return Intent(IntentName.GOOGLE, query)

    louder = _contains(
        normalized,
        (
            "lauter",
            "mach lauter",
            "lautstarke hoher",
            "lautstarke erhohen",
            "volumen hoher",
            "volumen hoch",
            "volumen erhohen",
            "lautstarke hoch",
            "mach die musik lauter",
            "musik lauter",
            "ton lauter",
            "ton hoher",
            "audio lauter",
            "sound louder",
            "increase volume",
            "turn it up",
            "turn up",
            "dreh auf",
        ),
    ) or (
        _contains(normalized, ("lautstarke", "volumen", "musik", "ton", "audio"))
        and _contains(normalized, ("erhohe", "erhohen", "hoch", "hoher", "auf"))
    )
    quieter = _contains(
        normalized,
        (
            "leiser",
            "mach leiser",
            "lautstarke niedriger",
            "lautstarke verringern",
            "volumen runter",
            "volumen niedriger",
            "lautstarke runter",
            "mach die musik leiser",
            "musik leiser",
            "ton leiser",
            "ton niedriger",
            "audio leiser",
            "sound quieter",
            "lower volume",
            "decrease volume",
            "turn it down",
            "turn down",
            "dreh runter",
        ),
    ) or (
        _contains(normalized, ("lautstarke", "volumen", "musik", "ton", "audio"))
        and _contains(
            normalized,
            ("verringere", "verringern", "runter", "niedriger"),
        )
    )
    if louder and not quieter:
        return Intent(IntentName.VOLUME_UP)
    if quieter and not louder:
        return Intent(IntentName.VOLUME_DOWN)

    if _contains(
        normalized,
        (
            "weiterspielen",
            "weiter spielen",
            "musik fortsetzen",
            "wiedergabe fortsetzen",
            "musik an",
            "spiel weiter",
            "spiel die musik weiter",
            "fortsetzen",
        ),
    ):
        return Intent(IntentName.PLAY)
    if _contains(
        normalized,
        (
            "pausieren",
            "pausiere",
            "musik pausieren",
            "musik pause",
            "wiedergabe pausieren",
            "halt die musik",
            "musik stopp",
            "pause",
            "stop die musik",
            "stoppe die musik",
            "stopp die musik",
            "stop music",
            "stop the music",
        ),
    ):
        return Intent(IntentName.PAUSE)

    previous_words = (
        "zuruck",
        "vorherige",
        "vorherigen",
        "vorheriger",
        "letzte",
        "letzten",
        "zuruckgehen",
    )
    next_words = (
        "weiter",
        "nachste",
        "nachsten",
        "nachster",
        "uberspringen",
        "skip",
    )
    media_words = ("song", "lied", "titel", "track", "musik", "stuck")
    has_media = _contains(normalized, media_words)
    if has_media and _contains(normalized, previous_words):
        return Intent(IntentName.PREVIOUS)
    if has_media and (
        _contains(normalized, next_words)
        or _contains(normalized, ("uberspringe", "uberspring"))
    ):
        return Intent(IntentName.NEXT)

    return Intent(IntentName.UNKNOWN)
