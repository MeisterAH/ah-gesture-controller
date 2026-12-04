import unittest

from gesture_controller.voice.intents import IntentName, parse_intent


class VoiceIntentTests(unittest.TestCase):
    def assert_intent(self, text, expected):
        self.assertEqual(parse_intent(text).name, expected)

    def test_volume_up_variants(self):
        for text in (
            "mach lauter",
            "mach das Volumen höher",
            "erhöhe die Lautstärke",
            "dreh die Musik auf",
            "mach den Ton lauter",
            "Ton höher",
            "increase volume",
        ):
            with self.subTest(text=text):
                self.assert_intent(text, IntentName.VOLUME_UP)

    def test_volume_down_variants(self):
        for text in (
            "mach leiser",
            "Volumen runter",
            "verringere die Lautstärke",
            "dreh die Musik runter",
            "mach den Ton leiser",
            "Ton niedriger",
            "lower volume",
        ):
            with self.subTest(text=text):
                self.assert_intent(text, IntentName.VOLUME_DOWN)

    def test_track_navigation(self):
        variants = {
            "spiel das nächste Lied": IntentName.NEXT,
            "Song weiter": IntentName.NEXT,
            "überspringe diesen Titel": IntentName.NEXT,
            "geh einen Titel zurück": IntentName.PREVIOUS,
            "spiel den vorherigen Song": IntentName.PREVIOUS,
            "das letzte Lied": IntentName.PREVIOUS,
        }
        for text, expected in variants.items():
            with self.subTest(text=text):
                self.assert_intent(text, expected)

    def test_pause_and_resume(self):
        variants = {
            "pausiere die Musik": IntentName.PAUSE,
            "Musik Pause": IntentName.PAUSE,
            "stop die Musik": IntentName.PAUSE,
            "stop the music": IntentName.PAUSE,
            "spiel die Musik weiter": IntentName.PLAY,
            "Wiedergabe fortsetzen": IntentName.PLAY,
        }
        for text, expected in variants.items():
            with self.subTest(text=text):
                self.assert_intent(text, expected)

    def test_google_query(self):
        intent = parse_intent("Suche nach Wetter morgen in Berlin")
        self.assertEqual(intent.name, IntentName.GOOGLE)
        self.assertEqual(intent.query, "Wetter morgen in Berlin")

        intent = parse_intent("Jarvis google Linux PipeWire")
        self.assertEqual(intent.name, IntentName.GOOGLE)
        self.assertEqual(intent.query, "Linux PipeWire")

    def test_natural_question_becomes_google_search(self):
        intent = parse_intent("Wie ist das Wetter morgen?")
        self.assertEqual(intent.name, IntentName.GOOGLE)
        self.assertEqual(intent.query, "Wie ist das Wetter morgen")

    def test_unknown_sentence(self):
        self.assert_intent("guten Morgen Jarvis", IntentName.UNKNOWN)


if __name__ == "__main__":
    unittest.main()
