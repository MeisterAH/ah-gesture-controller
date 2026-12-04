import unittest
from dataclasses import dataclass

from gesture_controller.finger_bend import FingerBendDetector


@dataclass
class P:
    x: float
    y: float


def open_hand(center_x: float = .5) -> list[P]:
    points = [P(center_x, .55) for _ in range(21)]
    points[0] = P(center_x, .75)
    for offset, indices in (
        (-.10, (5, 6, 7, 8)),
        (-.03, (9, 10, 11, 12)),
        (.04, (13, 14, 15, 16)),
        (.11, (17, 18, 19, 20)),
    ):
        for step, index in enumerate(indices):
            points[index] = P(center_x + offset, .58 - step * .10)
    return points


def bent_hand(center_x: float = .5) -> list[P]:
    points = open_hand(center_x)
    for offset, indices in (
        (-.10, (5, 6, 7, 8)),
        (-.03, (9, 10, 11, 12)),
        (.04, (13, 14, 15, 16)),
        (.11, (17, 18, 19, 20)),
    ):
        mcp, pip, dip, tip = indices
        points[mcp] = P(center_x + offset, .58)
        points[pip] = P(center_x + offset, .48)
        points[dip] = P(center_x + offset + .07, .51)
        points[tip] = P(center_x + offset + .08, .58)
    return points


class FingerBendDetectorTests(unittest.TestCase):
    @staticmethod
    def arm(detector: FingerBendDetector, hand_name: str) -> None:
        detector.update([open_hand()], [hand_name], 0.0)
        detector.update([open_hand()], [hand_name], 0.05)

    def test_right_hand_bend_selects_next(self):
        detector = FingerBendDetector()
        self.arm(detector, "Right")
        self.assertEqual(detector.update([bent_hand()], ["Right"], 0.2), "next")

    def test_left_hand_bend_selects_previous(self):
        detector = FingerBendDetector()
        self.arm(detector, "Left")
        self.assertEqual(
            detector.update([bent_hand()], ["Left"], 0.2), "previous"
        )

    def test_bent_hand_without_open_start_is_rejected(self):
        detector = FingerBendDetector()
        self.assertIsNone(detector.update([bent_hand()], ["Right"], 0.1))

    def test_large_palm_movement_is_rejected(self):
        detector = FingerBendDetector()
        self.arm(detector, "Right")
        self.assertIsNone(
            detector.update([bent_hand(.7)], ["Right"], 0.2)
        )

    def test_one_open_frame_is_not_enough(self):
        detector = FingerBendDetector()
        detector.update([open_hand()], ["Right"], 0.0)
        self.assertIsNone(detector.update([bent_hand()], ["Right"], 0.1))

    def test_short_tracking_dropout_keeps_gesture_armed(self):
        detector = FingerBendDetector()
        self.arm(detector, "Right")
        self.assertIsNone(detector.update([], [], 0.15))
        self.assertEqual(detector.update([bent_hand()], ["Right"], 0.25), "next")

    def test_one_temporarily_hidden_finger_is_tolerated(self):
        detector = FingerBendDetector()
        self.arm(detector, "Left")
        hand = bent_hand()
        # Keep the pinky straight while the other three fingers bend.
        source = open_hand()
        for index in (17, 18, 19, 20):
            hand[index] = source[index]
        self.assertEqual(detector.update([hand], ["Left"], 0.2), "previous")



if __name__ == "__main__":
    unittest.main()
