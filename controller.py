"""GestureNav Hybrid. In the preview window: p = pause/resume, q = quit."""
import logging
import sys
import time
from pathlib import Path

import cv2
import mediapipe as mp

from bridge.websocket_server import Bridge
from config import settings as S
from gestures import Engine
from mouse import Mouse

MODEL = Path(__file__).parent / "models" / "hand_landmarker.task"
WINDOW = "GestureNav"


def run(bridge, mouse):
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=MODEL.read_bytes()),
        running_mode=mp.tasks.vision.RunningMode.VIDEO, num_hands=2)
    camera = cv2.VideoCapture(S.CAMERA_INDEX, cv2.CAP_DSHOW)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    engine = Engine(mouse, bridge.send)
    try:
        if not camera.isOpened():
            raise RuntimeError("Cannot open the camera. Close other apps that use it.")
        with mp.tasks.vision.HandLandmarker.create_from_options(options) as model:
            last_ms, failures = 0, 0
            while True:
                ok, frame = camera.read()
                if not ok:
                    engine.reset()
                    failures += 1
                    if failures >= 30:
                        raise RuntimeError("Camera stopped sending frames.")
                    time.sleep(0.05)
                    continue
                failures = 0
                frame = cv2.flip(frame, 1)  # mirror once; landmarks then match the screen
                height, width = frame.shape[:2]
                image = mp.Image(image_format=mp.ImageFormat.SRGB,
                                 data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                last_ms = max(last_ms + 1, time.monotonic_ns() // 1_000_000)
                result = model.detect_for_video(image, last_ms)
                hands = [[(lm.x, lm.y) for lm in hand] for hand in result.hand_landmarks]
                try:
                    status = engine.update(hands, time.monotonic(), width / height)
                except mouse.api.FailSafeException:
                    engine.set_paused(True)
                    status = "PAUSED (fail-safe)"
                for hand in hands:
                    for x, y in hand:
                        cv2.circle(frame, (int(x * width), int(y * height)), 3, (0, 255, 0), -1)
                cv2.putText(frame, status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                            0.8, (0, 255, 255), 2)
                cv2.imshow(WINDOW, frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q") or cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                    break
                if key == ord("p"):
                    engine.set_paused(not engine.paused)
    finally:
        try:
            mouse.release()
        finally:
            camera.release()
            cv2.destroyAllWindows()


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("websockets").setLevel(logging.WARNING)
    if not MODEL.is_file():
        sys.exit("Model missing. Run: python download_model.py")
    bridge = Bridge()
    try:
        bridge.start()  # also stops a second controller from starting
        run(bridge, Mouse())
    except RuntimeError as error:
        sys.exit(str(error))
    except KeyboardInterrupt:
        pass
    finally:
        bridge.stop()


if __name__ == "__main__":
    main()