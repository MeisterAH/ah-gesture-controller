import unittest
from dataclasses import dataclass

from gesture_controller.gesture import classify_track_pistol


@dataclass
class P:
    x: float
    y: float


def pistol_physical_right() -> list[P]:
    return [
        P(.72, .65), P(.67, .58), P(.62, .53), P(.55, .48), P(.48, .42),
        P(.63, .53), P(.52, .53), P(.39, .53), P(.24, .53),
        P(.64, .58), P(.55, .56), P(.58, .62), P(.62, .60),
        P(.66, .62), P(.58, .60), P(.61, .66), P(.65, .63),
        P(.68, .65), P(.62, .64), P(.64, .69), P(.68, .66),
    ]


def reverse_index(hand: list[P]) -> None:
    base_x = hand[5].x
    for index in (6, 7, 8):
        hand[index].x = base_x - (hand[index].x - base_x)


class TrackPistolTests(unittest.TestCase):
    def test_left_hand_right_is_next(self):
        result = classify_track_pistol(pistol_physical_right(), "Left")
        self.assertTrue(result.matched, result.label)
        self.assertEqual(result.action, "next")

    def test_right_hand_left_is_previous(self):
        hand = pistol_physical_right()
        reverse_index(hand)
        result = classify_track_pistol(hand, "Right")
        self.assertTrue(result.matched, result.label)
        self.assertEqual(result.action, "previous")

    def test_left_hand_wrong_direction_is_rejected(self):
        hand = pistol_physical_right()
        reverse_index(hand)
        self.assertFalse(classify_track_pistol(hand, "Left").matched)

    def test_right_hand_wrong_direction_is_rejected(self):
        self.assertFalse(
            classify_track_pistol(pistol_physical_right(), "Right").matched
        )

    def test_open_middle_finger_is_rejected(self):
        hand = pistol_physical_right()
        hand[10], hand[11], hand[12] = P(.52, .58), P(.39, .58), P(.24, .58)
        self.assertFalse(classify_track_pistol(hand, "Left").matched)


if __name__ == "__main__":
    unittest.main()
