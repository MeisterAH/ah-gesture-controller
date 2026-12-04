import unittest
from dataclasses import dataclass

from gesture_controller.thumbs_up import both_thumbs_up, is_thumbs_up


@dataclass
class P:
    x: float
    y: float


def thumbs_up() -> list[P]:
    return [
        P(.50, .60),
        P(.45, .55), P(.46, .53), P(.47, .43), P(.48, .29),
        P(.44, .57), P(.42, .64), P(.46, .58), P(.48, .56),
        P(.50, .60), P(.49, .68), P(.52, .61), P(.53, .58),
        P(.55, .59), P(.56, .66), P(.58, .60), P(.58, .57),
        P(.60, .56), P(.62, .62), P(.63, .57), P(.62, .54),
    ]


class ThumbsUpTests(unittest.TestCase):
    def test_thumbs_up_matches(self):
        self.assertTrue(is_thumbs_up(thumbs_up()))

    def test_horizontal_thumb_does_not_match(self):
        hand = thumbs_up()
        hand[3], hand[4] = P(.60, .52), P(.75, .51)
        self.assertFalse(is_thumbs_up(hand))

    def test_extended_index_does_not_match(self):
        hand = thumbs_up()
        hand[6], hand[7], hand[8] = P(.44, .48), P(.44, .38), P(.44, .26)
        self.assertFalse(is_thumbs_up(hand))

    def test_two_thumbs_up_match(self):
        other = [P(point.x, point.y) for point in thumbs_up()]
        self.assertTrue(both_thumbs_up([other, thumbs_up()]))

    def test_one_thumb_up_does_not_match(self):
        self.assertFalse(both_thumbs_up([thumbs_up()]))

    def test_only_one_of_two_thumbs_up_does_not_match(self):
        invalid = thumbs_up()
        invalid[3], invalid[4] = P(.60, .52), P(.75, .51)
        self.assertFalse(both_thumbs_up([thumbs_up(), invalid]))


if __name__ == "__main__":
    unittest.main()
