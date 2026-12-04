import subprocess
import unittest
from unittest.mock import patch

from gesture_controller.player import PlayerController, PlayerError


class PlayerControllerTests(unittest.TestCase):
    @patch("gesture_controller.player.shutil.which", return_value=None)
    def test_missing_playerctl(self, _which):
        with self.assertRaisesRegex(PlayerError, "apt install"):
            PlayerController().next()

    @patch("gesture_controller.player.subprocess.run")
    @patch("gesture_controller.player.shutil.which", return_value="/usr/bin/playerctl")
    def test_selects_player(self, _which, run):
        PlayerController("spotify").next()
        run.assert_called_once_with(
            ["/usr/bin/playerctl", "--player", "spotify", "next"],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )

    @patch("gesture_controller.player.subprocess.run")
    @patch("gesture_controller.player.shutil.which", return_value="/usr/bin/playerctl")
    def test_previous_track(self, _which, run):
        PlayerController().previous()
        run.assert_called_once_with(
            ["/usr/bin/playerctl", "previous"],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )

    @patch("gesture_controller.player.subprocess.run")
    @patch("gesture_controller.player.shutil.which", return_value="/usr/bin/playerctl")
    def test_volume_up(self, _which, run):
        PlayerController().volume_up()
        self.assertEqual(
            run.call_args.args[0],
            ["/usr/bin/playerctl", "volume", "0.05+"],
        )

    @patch("gesture_controller.player.subprocess.run")
    @patch("gesture_controller.player.shutil.which", return_value="/usr/bin/playerctl")
    def test_volume_down(self, _which, run):
        PlayerController().volume_down(0.1)
        self.assertEqual(
            run.call_args.args[0],
            ["/usr/bin/playerctl", "volume", "0.10-"],
        )

    @patch("gesture_controller.player.subprocess.run")
    @patch("gesture_controller.player.shutil.which", return_value="/usr/bin/playerctl")
    def test_playing_player_is_explicitly_paused(self, _which, run):
        run.side_effect = [
            subprocess.CompletedProcess(["playerctl", "status"], 0, "Playing\n", ""),
            subprocess.CompletedProcess(["playerctl", "pause"], 0, "", ""),
        ]
        self.assertEqual(PlayerController().toggle_playback(), "Paused")
        self.assertEqual(
            [call.args[0] for call in run.call_args_list],
            [
                ["/usr/bin/playerctl", "status"],
                ["/usr/bin/playerctl", "pause"],
            ],
        )

    @patch("gesture_controller.player.subprocess.run")
    @patch("gesture_controller.player.shutil.which", return_value="/usr/bin/playerctl")
    def test_paused_player_is_explicitly_resumed(self, _which, run):
        run.side_effect = [
            subprocess.CompletedProcess(["playerctl", "status"], 0, "Paused\n", ""),
            subprocess.CompletedProcess(["playerctl", "play"], 0, "", ""),
        ]
        self.assertEqual(PlayerController().toggle_playback(), "Playing")
        self.assertEqual(
            [call.args[0] for call in run.call_args_list],
            [
                ["/usr/bin/playerctl", "status"],
                ["/usr/bin/playerctl", "play"],
            ],
        )

    @patch("gesture_controller.player.subprocess.run")
    @patch("gesture_controller.player.shutil.which", return_value="/usr/bin/playerctl")
    def test_player_error(self, _which, run):
        run.side_effect = subprocess.CalledProcessError(
            1, ["playerctl"], stderr="No players found"
        )
        with self.assertRaisesRegex(PlayerError, "No players found"):
            PlayerController().next()


if __name__ == "__main__":
    unittest.main()
