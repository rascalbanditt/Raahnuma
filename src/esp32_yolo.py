import time
import cv2
import numpy as np
from ultralytics import YOLO
from segmentation import WalkableSegmentationONNX


class ESP32YOLO:

    def __init__(self, source=None):

        # MODELS
        self.model = YOLO("../models/best.pt")
        self.segmenter = WalkableSegmentationONNX()

        # SOURCE 
        if source is None:
            source = "http://10.42.0.145:81/stream"

        self.cap = cv2.VideoCapture(source)

        if not self.cap.isOpened():
            print("Failed to open source:", source)
        else:
            print("Source opened:", source)

        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        self.frame_width = 320
        self.frame_height = 240

        # YOLO CONTROL
        self.yolo_interval = 3
        self.yolo_counter = 0
        self.last_detections = None  

        # SETTINGS 
        self.conf_threshold = 0.4
        self.seg_interval = 3
        self.seg_counter = 0

        self.seg_mask = None

        # STABILITY 
        self.det_history = []
        self.history_size = 5
        self.stable_threshold = 3
        self.last_stable_detections = []
        self.last_detection_time = 0

        # DANGER MAP 
        self.danger_map = {
            "person": 1.0,
            "chair": 0.8,
            "table": 0.7,
            "wall": 0.9,
            "stairs": 1.0,
            "door": 0.3,
            "Wing_door": 0.3,
            "pole": 0.9
        }

   
    def get_region(self, center_x):
        if center_x < self.frame_width / 3:
            return "LEFT"
        elif center_x < 2 * self.frame_width / 3:
            return "CENTER"
        else:
            return "RIGHT"

   
    def get_stable_detections(self, detections):

        current = [d["class"] for d in detections]

        self.det_history.append(current)

        if len(self.det_history) > self.history_size:
            self.det_history.pop(0)

        counts = {}

        for frame_list in self.det_history:
            for obj in frame_list:
                counts[obj] = counts.get(obj, 0) + 1

        stable_objects = []

        for obj, count in counts.items():
            if count >= self.stable_threshold:
                stable_objects.append(obj)

        stable_detections = [
            d for d in detections if d["class"] in stable_objects
        ]

        if stable_detections:
            self.last_stable_detections = stable_detections
            self.last_detection_time = time.time()
            return stable_detections

        if time.time() - self.last_detection_time < 0.5:
            return self.last_stable_detections

        return []

    
    def estimate_distance(self, bbox_height):

        ratio = bbox_height / self.frame_height

        if ratio > 0.45:
            return "NEAR"
        elif ratio > 0.25:
            return "MID"
        else:
            return "FAR"

  
    def get_detections(self):

        #flush old frames
        for _ in range(3):
            self.cap.grab()

        ret, frame = self.cap.read()

        if not ret:
            return None, [], self.seg_mask, 0.0

        frame = cv2.resize(frame, (self.frame_width, self.frame_height))

        # SEGMENTATION
        self.seg_counter += 1

        if self.seg_counter % self.seg_interval == 0:
            mask = self.segmenter.infer(frame)
            if mask is not None:
                self.seg_mask = mask.copy()

        # YOLO
        self.yolo_counter += 1

        if self.yolo_counter % self.yolo_interval == 0:
            results = self.model(frame, imgsz=224)
            if results is not None and len(results) > 0:
                self.last_detections = results
        else:
            results = self.last_detections

        if results is None or len(results) == 0:
            boxes = []
        elif hasattr(results[0], "boxes"):
            boxes = results[0].boxes
        else:
            boxes = []

        detections = []
        confidences = []

        # OBJECTS 
        for box in boxes:

            conf = float(box.conf[0])

            if conf < self.conf_threshold:
                continue

            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())

            cls = int(box.cls[0])
            name = self.model.names[cls]

            center_x = (x1 + x2) / 2
            center_y = (y1 + y2) / 2

            bbox_w = x2 - x1
            bbox_h = y2 - y1

            bbox_area = bbox_w * bbox_h

            region = self.get_region(center_x)
            distance_est = self.estimate_distance(bbox_h)

            base_danger = self.danger_map.get(name, 0.5)

            distance_multiplier = {
                "NEAR": 1.0,
                "MID": 0.7,
                "FAR": 0.4
            }

            danger_score = (
                base_danger *
                conf *
                distance_multiplier[distance_est]
            )

            # segmentation override
            if self.seg_mask is not None:
                self.seg_mask[y1:y2, x1:x2] = 0

            detections.append({
                "class": name,
                "conf": conf,
                "bbox": (x1, y1, x2, y2),
                "center_x": center_x,
                "center_y": center_y,
                "region": region,
                "bbox_area": bbox_area,
                "distance": distance_est,
                "danger": round(danger_score, 2)
            })

            confidences.append(conf)

        # FRAME CONF 
        frame_conf = (
            sum(confidences) / len(confidences)
            if confidences else 0.3
        )

        # STABILITY
        stable_detections = self.get_stable_detections(detections)

        return frame, stable_detections, self.seg_mask, frame_conf