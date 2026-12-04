import unittest
from subprocess import CompletedProcess
from unittest.mock import patch

from gesture_controller.notification import DesktopNotifier


class DesktopNotifierTests(unittest.TestCase):
    @patch("gesture_controller.notification.shutil.which", return_value=None)
    def test_missing_notify_send_is_nonfatal(self, _which):
        self.assertFalse(DesktopNotifier().send("Nächster Titel"))

    @patch("gesture_controller.notification.subprocess.run")
    @patch("gesture_controller.notification.threading.Timer")
    @patch(
        "gesture_controller.notification.shutil.which",
        return_value="/usr/bin/notify-send",
    )
    def test_sends_notification(self, _which, timer, run):
        run.return_value = CompletedProcess(["notify-send"], 0, "42\n", "")
        self.assertTrue(DesktopNotifier().send("Musik pausiert"))
        command = run.call_args.args[0]
        self.assertEqual(command[0], "/usr/bin/notify-send")
        self.assertIn("Musik pausiert", command)
        self.assertIn("--print-id", command)
        self.assertEqual(command[command.index("--expire-time") + 1], "1200")
        self.assertEqual(command[command.index("--urgency") + 1], "normal")
        timer.assert_called_once()
        timer.return_value.start.assert_called_once()


if __name__ == "__main__":
    unittest.main()
