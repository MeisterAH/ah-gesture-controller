"""Execution of parsed voice intents."""

from __future__ import annotations

from ..player import PlayerController
from .intents import Intent, IntentName
from .web_search import WebSearch, WebSearchError


class ActionError(RuntimeError):
    pass


class VoiceActions:
    def __init__(
        self,
        player: PlayerController | None = None,
        searcher: WebSearch | None = None,
    ) -> None:
        self.player = player or PlayerController()
        self.searcher = searcher or WebSearch()

    def execute(self, intent: Intent) -> str:
        if intent.name == IntentName.NEXT:
            self.player.next()
            return "Ich spiele den nächsten Titel."
        if intent.name == IntentName.PREVIOUS:
            self.player.previous()
            return "Ich spiele den vorherigen Titel."
        if intent.name == IntentName.PAUSE:
            self.player.pause()
            return "Musik pausiert."
        if intent.name == IntentName.PLAY:
            self.player.play()
            return "Musik wird fortgesetzt."
        if intent.name == IntentName.VOLUME_UP:
            self.player.volume_up()
            return "Ich mache die Musik lauter."
        if intent.name == IntentName.VOLUME_DOWN:
            self.player.volume_down()
            return "Ich mache die Musik leiser."
        if intent.name == IntentName.GOOGLE and intent.query:
            try:
                return self.searcher.answer(intent.query)
            except WebSearchError as exc:
                raise ActionError(str(exc)) from exc
        raise ActionError("Befehl nicht verstanden")
