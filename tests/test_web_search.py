import unittest

from gesture_controller.voice.web_search import WebSearch


class WebSearchTests(unittest.TestCase):
    def test_shorten_long_result(self):
        text = "Wort " * 100
        result = WebSearch._shorten(text.strip(), 60)
        self.assertLessEqual(len(result), 61)
        self.assertTrue(result.endswith("."))

    def test_shorten_prefers_complete_sentence(self):
        text = "Das ist eine vollständige Antwort. Danach folgen unwichtige Details " * 3
        self.assertEqual(
            WebSearch._shorten(text, 70),
            "Das ist eine vollständige Antwort. Danach folgen unwichtige Details.",
        )

    def test_clean_collapses_whitespace(self):
        self.assertEqual(WebSearch._clean(" Eins\n  zwei\t drei "), "Eins zwei drei")


if __name__ == "__main__":
    unittest.main()
