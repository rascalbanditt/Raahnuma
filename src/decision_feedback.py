import cv2

class DecisionFeedback:

    def __init__(self):
        pass

    def divide_frame(self, frame):
        h, w, _ = frame.shape

        left = frame[:, :w//3]
        center = frame[:, w//3:2*w//3]
        right = frame[:, 2*w//3:]

        return left, center, right

    def get_region_from_box(self, box, frame_width):
        x1, y1, x2, y2 = box
        cx = (x1 + x2) // 2

        if cx < frame_width // 3:
            return "LEFT"
        elif cx < 2 * frame_width // 3:
            return "CENTER"
        else:
            return "RIGHT"

    def analyze(self, detections, frame):
        """
        detections = list of dict:
        [{"box": [x1,y1,x2,y2], "label": "chair", "conf":0.8}, ...]
        """

        regions = {
            "LEFT": False,
            "CENTER": False,
            "RIGHT": False
        }

        h, w, _ = frame.shape

        for det in detections:
            label = det["label"]

            # ❗ Define non-walkable classes
            if label in ["chair", "table", "person", "sofa"]:
                region = self.get_region_from_box(det["box"], w)
                regions[region] = True

        return regions

    def generate_feedback(self, regions):
        """
        regions example:
        {"LEFT": False, "CENTER": True, "RIGHT": False}
        """

        if not regions["CENTER"]:
            return "GO STRAIGHT"

        if not regions["LEFT"]:
            return "MOVE LEFT"

        if not regions["RIGHT"]:
            return "MOVE RIGHT"

        return "STOP"