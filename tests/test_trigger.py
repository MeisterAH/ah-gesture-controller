import unittest

from gesture_controller.trigger import GestureTrigger


class GestureTriggerTests(unittest.TestCase):
    def test_requires_stable_frames_and_fires_once(self):
        trigger = GestureTrigger(stability_frames=3, cooldown_seconds=0)
        self.assertFalse(trigger.update(True, 0))
        self.assertFalse(trigger.update(True, 0.1))
        self.assertTrue(trigger.update(True, 0.2))
        self.assertFalse(trigger.update(True, 0.3))

    def test_rearms_only_after_release(self):
        trigger = GestureTrigger(
            stability_frames=1, cooldown_seconds=0, release_frames=2
        )
        self.assertTrue(trigger.update(True, 0))
        self.assertFalse(trigger.update(False, 1))
        self.assertFalse(trigger.update(True, 2))
        trigger.update(False, 3)
        trigger.update(False, 4)
        self.assertTrue(trigger.update(True, 5))

    def test_cooldown_is_enforced_after_rearm(self):
        trigger = GestureTrigger(
            stability_frames=1, cooldown_seconds=2, release_frames=1
        )
        self.assertTrue(trigger.update(True, 0))
        trigger.update(False, 0.5)
        self.assertFalse(trigger.update(True, 1))
        trigger.update(False, 1.1)
        self.assertTrue(trigger.update(True, 2.1))

    def test_invalid_configuration(self):
        with self.assertRaises(ValueError):
            GestureTrigger(stability_frames=0)


if __name__ == "__main__":
    unittest.main()

