import unittest
from unittest.mock import Mock

from gesture_controller.voice.actions import VoiceActions
from gesture_controller.voice.intents import Intent, IntentName


class VoiceActionsTests(unittest.TestCase):
    def setUp(self):
        self.player = Mock()
        self.actions = VoiceActions(self.player)

    def test_player_actions(self):
        cases = (
            (IntentName.NEXT, "next", "Ich spiele den nächsten Titel."),
            (IntentName.PREVIOUS, "previous", "Ich spiele den vorherigen Titel."),
            (IntentName.PAUSE, "pause", "Musik pausiert."),
            (IntentName.PLAY, "play", "Musik wird fortgesetzt."),
            (IntentName.VOLUME_UP, "volume_up", "Ich mache die Musik lauter."),
            (IntentName.VOLUME_DOWN, "volume_down", "Ich mache die Musik leiser."),
        )
        for name, method, message in cases:
            with self.subTest(name=name):
                self.player.reset_mock()
                self.assertEqual(self.actions.execute(Intent(name)), message)
                getattr(self.player, method).assert_called_once_with()

    def test_web_search_returns_spoken_answer(self):
        searcher = Mock()
        searcher.answer.return_value = "Laut den Suchergebnissen: Katzen schlafen."
        actions = VoiceActions(self.player, searcher)
        result = actions.execute(Intent(IntentName.GOOGLE, "katzen"))
        self.assertEqual(
            result,
            "Laut den Suchergebnissen: Katzen schlafen.",
        )
        searcher.answer.assert_called_once_with("katzen")


if __name__ == "__main__":
    unittest.main()
