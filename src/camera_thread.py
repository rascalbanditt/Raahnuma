import threading
import time
from esp32_yolo import ESP32YOLO


class CameraThread(threading.Thread):

    def __init__(self, state):
        super().__init__()

        self.camera = ESP32YOLO()
        self.state = state

        self.daemon = True

    def run(self):

        while True:

            (
                frame,
                detections,
                seg_mask,
                frame_confidence
            ) = self.camera.get_detections()

            if frame is None:
                continue

            with self.state.lock:

                # CAMERA 
                self.state.frame = frame
                self.state.detections = detections
                self.state.segmentation_mask = seg_mask

                # TIMING
                self.state.frame_timestamp = time.time()

                # CONFIDENCE 
                self.state.frame_confidence = frame_confidence