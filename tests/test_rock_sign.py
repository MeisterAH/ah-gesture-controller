import unittest
from dataclasses import dataclass

from gesture_controller.rock_sign import any_rock_sign, is_rock_sign


@dataclass
class P:
    x: float
    y: float


def rock_sign() -> list[P]:
    return [
        P(.50, .72),
        P(.46, .63), P(.48, .58), P(.51, .56), P(.53, .58),
        P(.43, .57), P(.42, .46), P(.41, .34), P(.40, .21),
        P(.49, .55), P(.48, .47), P(.51, .54), P(.52, .58),
        P(.55, .56), P(.55, .49), P(.57, .55), P(.57, .59),
        P(.62, .59), P(.64, .48), P(.66, .36), P(.68, .24),
    ]


class RockSignTests(unittest.TestCase):
    def test_rock_sign_matches(self):
        self.assertTrue(is_rock_sign(rock_sign()))

    def test_either_hand_can_match(self):
        self.assertTrue(any_rock_sign([rock_sign()]))

    def test_extended_middle_finger_is_rejected(self):
        hand = rock_sign()
        hand[10], hand[11], hand[12] = P(.49, .44), P(.49, .32), P(.49, .20)
        self.assertFalse(is_rock_sign(hand))

    def test_folded_pinky_is_rejected(self):
        hand = rock_sign()
        hand[18], hand[19], hand[20] = P(.63, .55), P(.61, .61), P(.59, .60)
        self.assertFalse(is_rock_sign(hand))

    def test_open_thumb_is_rejected(self):
        hand = rock_sign()
        hand[3], hand[4] = P(.35, .54), P(.20, .50)
        self.assertFalse(is_rock_sign(hand))


if __name__ == "__main__":
    unittest.main()
