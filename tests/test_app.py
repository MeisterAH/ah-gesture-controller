import unittest
from unittest.mock import Mock

from gesture_controller.app import GestureControllerApp
from gesture_controller.player import PlayerController
from gesture_controller.trigger import GestureTrigger


class FakeCv2:
    CAP_V4L2 = 200
    CAP_PROP_BUFFERSIZE = 38

    def __init__(self):
        self.capture = Mock()
        self.calls = []

    def VideoCapture(self, *args):
        self.calls.append(args)
        return self.capture


def app(source: str) -> GestureControllerApp:
    return GestureControllerApp(
        stream_url=source,
        model_path=Mock(),
        player=PlayerController(),
        trigger=GestureTrigger(),
        headless=True,
    )


class CaptureSelectionTests(unittest.TestCase):
    def test_local_camera_uses_v4l2_and_single_frame_buffer(self):
        cv2 = FakeCv2()
        result = app("/dev/video0")._open_capture(cv2)
        self.assertIs(result, cv2.capture)
        self.assertEqual(cv2.calls, [("/dev/video0", cv2.CAP_V4L2)])
        cv2.capture.set.assert_called_once_with(cv2.CAP_PROP_BUFFERSIZE, 1)

    def test_network_stream_uses_default_backend(self):
        cv2 = FakeCv2()
        app("http://camera/video")._open_capture(cv2)
        self.assertEqual(cv2.calls, [("http://camera/video",)])


if __name__ == "__main__":
    unittest.main()
