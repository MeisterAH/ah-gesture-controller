"""Short spoken answers based on live web-search snippets."""

from __future__ import annotations

import re


class WebSearchError(RuntimeError):
    pass


class WebSearch:
    def answer(self, query: str, max_results: int = 3) -> str:
        try:
            from ddgs import DDGS

            results = DDGS().text(
                query,
                region="de-de",
                safesearch="moderate",
                max_results=max_results,
            )
        except Exception as exc:
            raise WebSearchError(f"Websuche fehlgeschlagen: {exc}") from exc

        snippets: list[str] = []
        for result in results:
            body = self._clean(str(result.get("body") or ""))
            if not body or body in snippets:
                continue
            snippets.append(self._shorten(body, 180))
            if len(snippets) == 2:
                break
        if not snippets:
            raise WebSearchError("Keine passenden Suchergebnisse gefunden")
        return "Laut den Suchergebnissen: " + " ".join(snippets)

    @staticmethod
    def _clean(text: str) -> str:
        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def _shorten(text: str, limit: int) -> str:
        if len(text) <= limit:
            return text
        window = text[:limit]
        sentence_ends = [window.rfind(mark) for mark in ".!?"]
        sentence_end = max(sentence_ends)
        if sentence_end >= 70:
            return window[: sentence_end + 1]
        shortened = window.rsplit(" ", 1)[0].rstrip(" ,;:")
        dangling = {
            "der", "die", "das", "den", "dem", "des", "ein", "eine", "einer",
            "eines", "und", "oder", "mit", "von", "zu", "im", "in", "auf",
        }
        words = shortened.split()
        while words and words[-1].casefold() in dangling:
            words.pop()
        shortened = " ".join(words)
        return shortened + "."
