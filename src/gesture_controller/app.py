"""Video ingestion, MediaPipe inference, rendering, and event dispatch."""

from __future__ import annotations

import logging
import time
from pathlib import Path

from .gesture import GestureResult, classify_track_pistol
from .microphone import MicrophoneController, MicrophoneError
from .notification import DesktopNotifier
from .player import PlayerController, PlayerError
from .rock_sign import any_rock_sign
from .finger_bend import FingerBendDetector
from .thumbs_up import both_thumbs_up
from .trigger import GestureTrigger
from .workspace import WorkspaceController, WorkspaceError

LOGGER = logging.getLogger(__name__)
WINDOW_TITLE = "AH Gesture Controller"


class GestureControllerApp:
    def __init__(
        self,
        stream_url: str,
        model_path: Path,
        player: PlayerController,
        trigger: GestureTrigger,
        headless: bool = False,
        notifier: DesktopNotifier | None = None,
        mirror: bool = False,
        preview_width: int = 1280,
        preview_height: int = 720,
        inference_width: int = 640,
        microphone: MicrophoneController | None = None,
        microphone_trigger: GestureTrigger | None = None,
        playback_trigger: GestureTrigger | None = None,
        finger_bend_detector: FingerBendDetector | None = None,
        workspace: WorkspaceController | None = None,
    ) -> None:
        self.stream_url = stream_url
        self.model_path = model_path
        self.player = player
        self.trigger = trigger
        self.headless = headless
        self.notifier = notifier or DesktopNotifier()
        self.mirror = mirror
        self.preview_width = preview_width
        self.preview_height = preview_height
        self.inference_width = inference_width
        self.microphone = microphone or MicrophoneController()
        self.microphone_trigger = microphone_trigger or GestureTrigger(
            stability_frames=3,
            cooldown_seconds=1.2,
            release_frames=3,
        )
        self.playback_trigger = playback_trigger or GestureTrigger(
            stability_frames=3,
            cooldown_seconds=1.2,
            release_frames=3,
        )
        self.finger_bend_detector = finger_bend_detector or FingerBendDetector()
        self.workspace = workspace or WorkspaceController()

    def run(self) -> int:
        try:
            import cv2
            import mediapipe as mp
        except ImportError as exc:
            LOGGER.error(
                "Python-Abhängigkeit fehlt (%s). Bitte zuerst `pip install -e .` ausführen.",
                exc.name,
            )
            return 2

        if not self.model_path.is_file():
            LOGGER.error(
                "Hand-Modell fehlt: %s. Bitte `gesture-controller --download-model` ausführen.",
                self.model_path,
            )
            return 2

        base_options = mp.tasks.BaseOptions(model_asset_path=str(self.model_path))
        video_options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=0.45,
            min_hand_presence_confidence=0.45,
            min_tracking_confidence=0.45,
        )
        discovery_options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=mp.tasks.vision.RunningMode.IMAGE,
            num_hands=2,
            min_hand_detection_confidence=0.40,
            min_hand_presence_confidence=0.40,
        )

        with (
            mp.tasks.vision.HandLandmarker.create_from_options(
                video_options
            ) as detector,
            mp.tasks.vision.HandLandmarker.create_from_options(
                discovery_options
            ) as discovery_detector,
        ):
            return self._capture_loop(cv2, mp, detector, discovery_detector)

    def _capture_loop(self, cv2, mp, detector, discovery_detector) -> int:
        capture = None
        retry_delay = 1.0
        timestamp_ms = 0
        frame_number = 0
        visible_hand_count = 0
        last_status = "Verbinde …"
        if not self.headless:
            cv2.namedWindow(
                WINDOW_TITLE,
                cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO,
            )
            cv2.resizeWindow(
                WINDOW_TITLE,
                self.preview_width,
                self.preview_height,
            )
        try:
            while True:
                if capture is None or not capture.isOpened():
                    if capture is not None:
                        capture.release()
                    LOGGER.info("Verbinde mit %s", self.stream_url)
                    capture = self._open_capture(cv2)
                    if not capture.isOpened():
                        last_status = f"Stream nicht erreichbar – neuer Versuch in {retry_delay:.0f}s"
                        LOGGER.warning(last_status)
                        if self._show_connection_frame(cv2, last_status):
                            return 0
                        time.sleep(retry_delay)
                        retry_delay = min(10.0, retry_delay * 2)
                        continue
                    capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    retry_delay = 1.0
                    last_status = "Verbunden"
                    LOGGER.info(last_status)

                ok, frame = capture.read()
                if not ok:
                    last_status = "Stream unterbrochen – verbinde neu"
                    LOGGER.warning(last_status)
                    capture.release()
                    continue

                if self.mirror:
                    frame = cv2.flip(frame, 1)

                analysis_frame = frame
                frame_height, frame_width = frame.shape[:2]
                if frame_width > self.inference_width:
                    analysis_height = max(
                        1, round(frame_height * self.inference_width / frame_width)
                    )
                    analysis_frame = cv2.resize(
                        frame,
                        (self.inference_width, analysis_height),
                        interpolation=cv2.INTER_AREA,
                    )

                rgb = cv2.cvtColor(analysis_frame, cv2.COLOR_BGR2RGB)
                image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
                frame_number += 1
                actively_discover = visible_hand_count == 0 or (
                    visible_hand_count == 1 and frame_number % 6 == 0
                )
                if actively_discover:
                    result = discovery_detector.detect(image)
                else:
                    timestamp_ms = max(
                        timestamp_ms + 1,
                        time.monotonic_ns() // 1_000_000,
                    )
                    result = detector.detect_for_video(image, timestamp_ms)
                visible_hand_count = len(result.hand_landmarks)

                classifications = []
                handedness_labels = []
                for index, hand in enumerate(result.hand_landmarks):
                    handedness = None
                    if index < len(result.handedness) and result.handedness[index]:
                        handedness = result.handedness[index][0].category_name
                    handedness_labels.append(handedness)
                    classifications.append(
                        classify_track_pistol(hand, handedness)
                    )
                best = self._best_result(classifications)
                now = time.monotonic()
                playback_gesture = self.playback_trigger.update(
                    any_rock_sign(result.hand_landmarks),
                    now,
                )
                microphone_gesture = self.microphone_trigger.update(
                    both_thumbs_up(result.hand_landmarks) and not playback_gesture,
                    now,
                )
                workspace_swipe = self.finger_bend_detector.update(
                    result.hand_landmarks,
                    handedness_labels,
                    now,
                )
                triggered = self.trigger.update(
                    best.matched
                    and not playback_gesture
                    and not microphone_gesture
                    and workspace_swipe is None,
                    now,
                )
                action_status = ""
                if microphone_gesture:
                    try:
                        if self.microphone.toggle_mute():
                            action_status = "Mikrofon stummgeschaltet"
                        else:
                            action_status = "Mikrofon wieder aktiviert"
                        LOGGER.info(action_status)
                        self.notifier.send(action_status)
                    except MicrophoneError as exc:
                        action_status = f"Mikrofon-Fehler: {exc}"
                        LOGGER.error(action_status)
                elif workspace_swipe:
                    try:
                        changed = self.workspace.switch(workspace_swipe)
                        if changed:
                            action_status = (
                                "Nächster Workspace"
                                if workspace_swipe == "next"
                                else "Vorheriger Workspace"
                            )
                        else:
                            action_status = (
                                "Bereits letzter Workspace"
                                if workspace_swipe == "next"
                                else "Bereits erster Workspace"
                            )
                        LOGGER.info(action_status)
                        self.notifier.send(action_status)
                    except WorkspaceError as exc:
                        action_status = f"Workspace-Fehler: {exc}"
                        LOGGER.error(action_status)
                elif playback_gesture or triggered:
                    try:
                        if playback_gesture:
                            playback_status = self.player.toggle_playback()
                            if playback_status.casefold() == "playing":
                                action_status = "Musik fortgesetzt"
                            elif playback_status.casefold() == "paused":
                                action_status = "Musik pausiert"
                            else:
                                action_status = "Wiedergabe umgeschaltet"
                        elif best.action == "next":
                            self.player.next()
                            action_status = "Nächster Titel"
                        else:
                            self.player.previous()
                            action_status = "Vorheriger Titel"
                        LOGGER.info(action_status)
                        self.notifier.send(action_status)
                    except PlayerError as exc:
                        action_status = f"Player-Fehler: {exc}"
                        LOGGER.error(action_status)

                if not self.headless:
                    self._draw(cv2, frame, result, best, last_status, action_status)
                    cv2.imshow(WINDOW_TITLE, frame)
                    if cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q"), 27):
                        return 0
        except KeyboardInterrupt:
            LOGGER.info("Beendet")
            return 0
        finally:
            if capture is not None:
                capture.release()
            if not self.headless:
                cv2.destroyAllWindows()

    def _open_capture(self, cv2):
        if self.stream_url.startswith("/dev/video"):
            capture = cv2.VideoCapture(self.stream_url, cv2.CAP_V4L2)
            # A single-frame driver buffer avoids processing stale webcam
            # frames when inference briefly takes longer than capture.
            capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            return capture
        return cv2.VideoCapture(self.stream_url)

    @staticmethod
    def _best_result(results: list[GestureResult]) -> GestureResult:
        if not results:
            return GestureResult(False, "Keine Hand")
        return max(results, key=lambda result: (result.matched, result.direction_score))

    def _show_connection_frame(self, cv2, status: str) -> bool:
        if self.headless:
            return False
        import numpy as np

        frame = np.zeros((360, 640, 3), dtype=np.uint8)
        cv2.putText(
            frame, status, (20, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 180, 255), 2
        )
        cv2.imshow(WINDOW_TITLE, frame)
        return cv2.waitKey(1) & 0xFF in (ord("q"), ord("Q"), 27)

    def _draw(self, cv2, frame, result, gesture, connection, action) -> None:
        height, width = frame.shape[:2]
        connections = (
            (0, 1), (1, 2), (2, 3), (3, 4),
            (0, 5), (5, 6), (6, 7), (7, 8),
            (5, 9), (9, 10), (10, 11), (11, 12),
            (9, 13), (13, 14), (14, 15), (15, 16),
            (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
        )
        for hand in result.hand_landmarks:
            points = [(int(p.x * width), int(p.y * height)) for p in hand]
            for start, end in connections:
                cv2.line(frame, points[start], points[end], (80, 220, 80), 2)
            for point in points:
                cv2.circle(frame, point, 3, (40, 80, 255), -1)

        color = (50, 220, 50) if gesture.matched else (0, 190, 255)
        lines = [connection, gesture.label, "Bereit" if self.trigger.armed else "Geste lösen"]
        if action:
            lines.append(action)
        for index, text in enumerate(lines):
            cv2.putText(
                frame,
                text,
                (15, 30 + index * 28),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                color if index == 1 else (240, 240, 240),
                2,
            )
