import cv2
import time
import os
from ultralytics import YOLO
from stairnet import StairNet


class ESP32Navigation:

    def __init__(self):
        print("🚀 Initializing system...")

        # MODELS 
        self.yolo = YOLO("/home/sprojpi/Desktop/raahnuma/models/best.pt")
        self.stairnet = StairNet()

        print("Models loaded")

        # VIDEO 
        self.cap = cv2.VideoCapture("/home/sprojpi/Desktop/raahnuma/test_videos/eedepartment_stairs.mp4")

        if not self.cap.isOpened():
            print("ERROR: Video not opened")
        else:
            print("Video opened")

        self.frame_width = 320
        self.frame_height = 240

        # YOLO SETTINGS 
        self.conf_threshold = 0.4
        self.min_area = 200
        self.near_region = 0.3

        # STABILITY 
        self.feedback_history = []
        self.history_size = 5
        self.stable_threshold = 2
        self.last_output = None

        # AUDIO 
        self.audio_path = "/home/sprojpi/Desktop/raahnuma/audio_files"

        self.audio_files = {
            "GO STRAIGHT": "straight_fixed.wav",
            "MOVE LEFT": "Slight_left_fixed.wav",
            "MOVE RIGHT": "Slight_right_fixed.wav",
            "STOP": "stop_fixed.wav",
            "STAIRS": "stairs_fixed.wav"
        }

        self.last_audio_time = 0
        self.audio_cooldown = 2.5

        # STAIR 
        self.stair_conf_threshold = 0.8

    # AUDIO 
    def play_audio(self, key):

        current_time = time.time()

        if current_time - self.last_audio_time < self.audio_cooldown:
            return

        if key not in self.audio_files:
            print("No mapping:", key)
            return

        file_path = os.path.join(self.audio_path, self.audio_files[key])

        if not os.path.exists(file_path):
            print("File not found:", file_path)
            return

        print("Playing:", key)

        os.system("amixer -c 2 sset Speaker 100%")

        os.system(f'aplay -D hw:2,0 "{file_path}"')

        self.last_audio_time = current_time

    # FRAME 
    def get_frame(self):
        ret, frame = self.cap.read()

        if not ret:
            print("Restarting video...")
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            return None

        return cv2.resize(frame, (self.frame_width, self.frame_height))

    # YOLO 
    def get_yolo_detections(self, frame):

        results = self.yolo(frame, imgsz=256)

        detections = []

        for box in results[0].boxes:

            conf = float(box.conf[0])
            if conf < self.conf_threshold:
                continue

            x1, y1, x2, y2 = box.xyxy[0].tolist()

            if (x2 - x1) * (y2 - y1) < self.min_area:
                continue

            if y2 < self.frame_height * self.near_region:
                continue

            cls = int(box.cls[0])
            name = self.yolo.names[cls]

            if name != "person":
                continue

            detections.append((x1, x2))

        return detections

    # REGIONS 
    def analyze_regions(self, detections):

        regions = {"LEFT": False, "CENTER": False, "RIGHT": False}

        for x1, x2 in detections:

            if x1 < self.frame_width // 3:
                regions["LEFT"] = True

            if x2 > self.frame_width // 3 and x1 < 2 * self.frame_width // 3:
                regions["CENTER"] = True

            if x2 > 2 * self.frame_width // 3:
                regions["RIGHT"] = True

        return regions

    # DECISION 
    def generate_feedback(self, regions):

        if not regions["CENTER"]:
            return "GO STRAIGHT"

        if not regions["LEFT"]:
            return "MOVE LEFT"

        if not regions["RIGHT"]:
            return "MOVE RIGHT"

        return "STOP"

    # STAIR 
    def get_stair_prediction(self, frame):

        result = self.stairnet.infer(frame)

        cls = int(result["class"])
        conf = float(result["confidence"])

        return (cls == 1 and conf >= self.stair_conf_threshold)

    # STABILITY 
    def get_stable_output(self, decision):

        self.feedback_history.append(decision)

        if len(self.feedback_history) > self.history_size:
            self.feedback_history.pop(0)

        counts = {}
        for d in self.feedback_history:
            counts[d] = counts.get(d, 0) + 1

        best = max(counts, key=counts.get)

        if counts[best] >= self.stable_threshold and best != self.last_output:
            self.last_output = best
            return best

        return None


# MAIN 
if __name__ == "__main__":

    system = ESP32Navigation()

    while True:

        frame = system.get_frame()
        if frame is None:
            continue

        detections = system.get_yolo_detections(frame)

        regions = system.analyze_regions(detections)
        print("REGIONS:", regions)

        decision = system.generate_feedback(regions)

        if system.get_stair_prediction(frame):
            decision = "STAIRS"

        stable = system.get_stable_output(decision)

        if stable:
            print("STABLE:", stable)

            if stable == "STAIRS":
                system.audio_cooldown = 5
            else:
                system.audio_cooldown = 2.5

            system.play_audio(stable)

        if cv2.waitKey(1) & 0xFF == 27:
            break

    system.cap.release()
    cv2.destroyAllWindows()