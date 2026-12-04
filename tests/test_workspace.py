import unittest
from unittest.mock import Mock, patch

from gesture_controller.workspace import WorkspaceController, WorkspaceError


class WorkspaceControllerTests(unittest.TestCase):
    @patch.dict("os.environ", {"XDG_SESSION_TYPE": "x11"})
    @patch("gesture_controller.workspace.subprocess.run")
    @patch("gesture_controller.workspace.shutil.which", return_value="/usr/bin/xdotool")
    def test_next_workspace(self, _which, run):
        run.side_effect = [
            Mock(stdout="0\n"),
            Mock(stdout="3\n"),
            Mock(stdout=""),
        ]
        self.assertTrue(WorkspaceController().switch("next"))
        self.assertEqual(
            run.call_args_list[-1].args[0],
            ["/usr/bin/xdotool", "key", "--clearmodifiers", "ctrl+alt+Right"],
        )

    @patch.dict("os.environ", {"XDG_SESSION_TYPE": "x11"})
    @patch("gesture_controller.workspace.subprocess.run")
    @patch("gesture_controller.workspace.shutil.which", return_value="/usr/bin/xdotool")
    def test_previous_is_ignored_on_first_workspace(self, _which, run):
        run.side_effect = [
            Mock(stdout="0\n"),
            Mock(stdout="3\n"),
        ]
        self.assertFalse(WorkspaceController().switch("previous"))
        self.assertEqual(run.call_count, 2)

    @patch.dict("os.environ", {"XDG_SESSION_TYPE": "wayland"})
    def test_wayland_reports_clear_error(self):
        with self.assertRaisesRegex(WorkspaceError, "X11"):
            WorkspaceController().switch("next")


if __name__ == "__main__":
    unittest.main()
