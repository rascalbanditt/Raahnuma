
# for very frame, StairNet gives stair_detected = True/False
# those results go into a history of the last 7 frames
# if at least 5 are positive, stair mode turns on
# once on, the system keeps saying STAIRS AHEAD for 5 to 10  seconds
# during that time, YOLO still runs, but its feedback is not the main output
# after 10 seconds, stair mode turn off and 
#  YOLO feedba


import cv2
import time
import numpy as np
from esp32_yolo import ESP32YOLO


class NavigationSystem:

    def __init__(self, source):

        print("🚀 Initializing Navigation System...")
        self.camera = ESP32YOLO(source)

        # STABILITY 
        self.history = []
        self.history_size = 5
        self.threshold = 3
        self.last_output = None

        self.current_display = None

    #sEGMENTATION 
    def segmentation_direction(self, mask):

        if mask is None:
            return None

        h, w = mask.shape

        left = mask[:, :w//3]
        center = mask[:, w//3:2*w//3]
        right = mask[:, 2*w//3:]

        left_score = np.sum(left)
        center_score = np.sum(center)
        right_score = np.sum(right)

        if center_score > max(left_score, right_score):
            return "FORWARD"
        elif left_score > right_score:
            return "LEFT"
        elif right_score > left_score:
            return "RIGHT"

        return "STOP"

    #YOLO SEMANTIC 
    def yolo_semantic(self, detections, frame):

        h, w, _ = frame.shape

        person_center = False
        door_regions = {"LEFT": False, "CENTER": False, "RIGHT": False}

        for det in detections:

            name = det["class"]
            conf = det["conf"]

            if conf < 0.4:
                continue

            x1, y1, x2, y2 = det["bbox"]

            #near objects only
            if y2 < h * 0.3:
                continue

            center_x = (x1 + x2) / 2

            #PERSON to safety
            if name == "person":
                if w//3 < center_x < 2*w//3:
                    person_center = True

            #door to navigation
            if name == "Wing_door":

                if center_x < w // 3:
                    door_regions["LEFT"] = True
                elif center_x < 2 * w // 3:
                    door_regions["CENTER"] = True
                else:
                    door_regions["RIGHT"] = True

        return person_center, door_regions

    # FUSION 
    def fuse(self, seg_dir, yolo_info):

        person_center, door_regions = yolo_info

        #SAFETY FIRST
        if person_center:
            return "STOP"

        #DOOR PRIORITY
        if door_regions["CENTER"]:
            return "FORWARD"

        if door_regions["LEFT"]:
            return "LEFT"

        if door_regions["RIGHT"]:
            return "RIGHT"

        #DEFAULT segmentation
        return seg_dir

    #STABILITY 
    def stable_output(self, new):

        if new is None:
            return None

        self.history.append(new)

        if len(self.history) > self.history_size:
            self.history.pop(0)

        counts = {}
        for x in self.history:
            counts[x] = counts.get(x, 0) + 1

        best = max(counts, key=counts.get)

        if counts[best] >= self.threshold:
            if best != self.last_output:
                self.last_output = best
                return best

        return None


# MAIN 
if __name__ == "__main__":

    VIDEO_PATH = "/home/sprojpi/Desktop/raahnuma/test_videos/new_test1.mp4"

    system = NavigationSystem(VIDEO_PATH)

    while True:

        frame, detections, mask, frame_conf = system.camera.get_detections()

        if frame is None:
            continue

        display = frame.copy()

        # SEGMENTATION 
        seg_dir = system.segmentation_direction(mask)

        if mask is not None:
            overlay = np.zeros_like(frame)
            overlay[mask == 1] = (0, 255, 0)
            display = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)

        # YOLO 
        yolo_info = system.yolo_semantic(detections, frame)

        # FINAL DECISION 
        final_dir = system.fuse(seg_dir, yolo_info)

        stable = system.stable_output(final_dir)

        if stable:
            system.current_display = stable
            print("STABLE:", stable)

        #DRAW REGIONS 
        h, w, _ = display.shape

        cv2.line(display, (w//3, 0), (w//3, h), (255, 0, 0), 2)
        cv2.line(display, (2*w//3, 0), (2*w//3, h), (255, 0, 0), 2)

        #DRAW YOLO BOXES + CONF 
        for det in detections:

            x1, y1, x2, y2 = det["bbox"]
            name = det["class"]
            conf = det["conf"]

            color = (0, 255, 0)

            if name == "person":
                color = (0, 0, 255)
            elif name == "Wing_door":
                color = (255, 255, 0)

            cv2.rectangle(display, (x1, y1), (x2, y2), color, 2)

            label = f"{name} {conf:.2f}"
            y_text = max(20, y1)

            cv2.putText(display,
                        label,
                        (x1, y_text - 5),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.5,
                        color,
                        2)

        #DISPLAY TEXT 
        if system.current_display:
            cv2.putText(display,
                        system.current_display,
                        (20, 50),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (255, 255, 255),
                        2)

        #Debug info
        cv2.putText(display, f"SEG: {seg_dir}", (20, 200),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)

        cv2.putText(display, f"FRAME CONF: {frame_conf:.2f}", (20, 220),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)

        cv2.imshow("NAVIGATION", display)

        time.sleep(0.1)

        if cv2.waitKey(1) == 27:
            break

    system.camera.cap.release()
    cv2.destroyAllWindows()