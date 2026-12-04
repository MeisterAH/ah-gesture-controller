import subprocess
import unittest
from unittest.mock import patch

from gesture_controller.microphone import MicrophoneController, MicrophoneError


class MicrophoneControllerTests(unittest.TestCase):
    @patch("gesture_controller.microphone.subprocess.run")
    @patch("gesture_controller.microphone.shutil.which")
    def test_wpctl_mutes_and_verifies(self, which, run):
        which.side_effect = lambda name: "/usr/bin/wpctl" if name == "wpctl" else None
        run.side_effect = [
            subprocess.CompletedProcess(["wpctl"], 0, "", ""),
            subprocess.CompletedProcess(["wpctl"], 0, "Volume: 0.50 [MUTED]\n", ""),
        ]
        self.assertTrue(MicrophoneController().mute())
        self.assertEqual(
            [call.args[0][1] for call in run.call_args_list],
            ["set-mute", "get-volume"],
        )

    @patch("gesture_controller.microphone.subprocess.run")
    @patch("gesture_controller.microphone.shutil.which")
    def test_pactl_fallback(self, which, run):
        which.side_effect = lambda name: "/usr/bin/pactl" if name == "pactl" else None
        run.side_effect = [
            subprocess.CompletedProcess(["pactl"], 0, "", ""),
            subprocess.CompletedProcess(["pactl"], 0, "Mute: yes\n", ""),
            subprocess.CompletedProcess(["pactl"], 0, "", ""),
        ]
        self.assertTrue(MicrophoneController().mute())

    @patch("gesture_controller.microphone.subprocess.run")
    @patch("gesture_controller.microphone.shutil.which")
    def test_active_discord_capture_stream_is_muted(self, which, run):
        which.side_effect = lambda name: "/usr/bin/pactl" if name == "pactl" else None
        run.side_effect = [
            subprocess.CompletedProcess(["pactl"], 0, "", ""),
            subprocess.CompletedProcess(["pactl"], 0, "Mute: yes\n", ""),
            subprocess.CompletedProcess(
                ["pactl"], 0, "91\t42\tPipeWire\tfloat32le\t2ch\t48000Hz\n", ""
            ),
            subprocess.CompletedProcess(["pactl"], 0, "", ""),
            subprocess.CompletedProcess(["pactl"], 0, "Mute: yes\n", ""),
        ]
        self.assertTrue(MicrophoneController().mute())
        commands = [call.args[0] for call in run.call_args_list]
        self.assertIn(
            ["/usr/bin/pactl", "set-source-output-mute", "91", "1"],
            commands,
        )
        self.assertFalse(
            any("get-source-output-mute" in command for command in commands)
        )

    @patch("gesture_controller.microphone.subprocess.run")
    @patch("gesture_controller.microphone.shutil.which")
    def test_toggle_unmutes_an_already_muted_microphone(self, which, run):
        which.side_effect = lambda name: "/usr/bin/wpctl" if name == "wpctl" else None
        run.side_effect = [
            subprocess.CompletedProcess(["wpctl"], 0, "Volume: 0.50 [MUTED]\n", ""),
            subprocess.CompletedProcess(["wpctl"], 0, "", ""),
            subprocess.CompletedProcess(["wpctl"], 0, "Volume: 0.50\n", ""),
        ]
        self.assertFalse(MicrophoneController().toggle_mute())
        self.assertEqual(
            run.call_args_list[1].args[0],
            ["/usr/bin/wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "0"],
        )

    @patch("gesture_controller.microphone.subprocess.run")
    @patch("gesture_controller.microphone.shutil.which")
    def test_toggle_mutes_an_active_microphone(self, which, run):
        which.side_effect = lambda name: "/usr/bin/wpctl" if name == "wpctl" else None
        run.side_effect = [
            subprocess.CompletedProcess(["wpctl"], 0, "Volume: 0.50\n", ""),
            subprocess.CompletedProcess(["wpctl"], 0, "", ""),
            subprocess.CompletedProcess(["wpctl"], 0, "Volume: 0.50 [MUTED]\n", ""),
        ]
        self.assertTrue(MicrophoneController().toggle_mute())

    @patch("gesture_controller.microphone.shutil.which", return_value=None)
    def test_missing_audio_tools(self, _which):
        with self.assertRaises(MicrophoneError):
            MicrophoneController().mute()


if __name__ == "__main__":
    unittest.main()
