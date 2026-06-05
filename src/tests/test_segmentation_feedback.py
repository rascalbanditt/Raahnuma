import cv2
import numpy as np
import time
from ultralytics import YOLO


class FeedbackSegmentation:

    def __init__(self):

        print("🚀 Initializing...")

        #  LOAD YOUR MODEL
        self.model = YOLO("/home/sprojpi/Desktop/raahnuma/models/seg_best.pt")

        #  VIDEO
        self.cap = cv2.VideoCapture("/home/sprojpi/Desktop/raahnuma/test_videos/eedepartment_stairs.mp4")

        self.width = 320
        self.height = 240

        #  CLASS GROUPS
        self.walkable = {"floor", "footpath", "road", "stairs"}
        self.transition = {"door"}

        #  CONFIDENCE THRESHOLDS
        self.walkable_high = 0.60
        self.walkable_low = 0.35
        self.obstacle_thresh = 0.35

        #  STABILITY
        self.history = []
        self.history_size = 5
        self.stable_threshold = 3
        self.last_output = None

        print("Ready")

    
    #SEGMENTATION
    
    def build_zone_masks(self, frame):

        results = self.model(frame, imgsz=256)[0]

        h, w, _ = frame.shape

        walkable_mask = np.zeros((h, w), dtype=np.uint8)
        transition_mask = np.zeros((h, w), dtype=np.uint8)
        obstacle_mask = np.zeros((h, w), dtype=np.uint8)

        for box in results.boxes:

            conf = float(box.conf[0])
            cls = int(box.cls[0])
            name = results.names[cls]

            x1, y1, x2, y2 = map(int, box.xyxy[0])

            #WALKABLE
            if name in self.walkable:

                if conf >= self.walkable_high:
                    walkable_mask[y1:y2, x1:x2] = 255

                elif conf >= self.walkable_low:
                    transition_mask[y1:y2, x1:x2] = 255

            #TRANSITION
            elif name in self.transition:

                if conf >= self.walkable_low:
                    transition_mask[y1:y2, x1:x2] = 255

            #  OBSTACLE
            else:

                if conf >= self.obstacle_thresh:
                    obstacle_mask[y1:y2, x1:x2] = 255

        return walkable_mask, transition_mask, obstacle_mask

    
    #VISUALIZATION
    
    def draw_masks(self, frame, walkable, transition, obstacle):

        overlay = frame.copy()

        overlay[walkable == 255] = (0, 255, 0)
        overlay[transition == 255] = (0, 255, 255)
        overlay[obstacle == 255] = (0, 0, 255)

        return cv2.addWeighted(overlay, 0.4, frame, 0.6, 0)

    #REGION ANALYSIS
    
    def analyze(self, walkable, obstacle):

        h, w = walkable.shape

        regions = {"LEFT": False, "CENTER": False, "RIGHT": False}

        left_o = obstacle[:, :w//3]
        mid_o = obstacle[:, w//3:2*w//3]
        right_o = obstacle[:, 2*w//3:]

        # obstacle dominates
        if np.sum(left_o) > 500:
            regions["LEFT"] = True

        if np.sum(mid_o) > 500:
            regions["CENTER"] = True

        if np.sum(right_o) > 500:
            regions["RIGHT"] = True

        return regions

    
    #FEEDBACK LOGIC
    
    def decide(self, regions):

        if not regions["CENTER"]:
            return "GO STRAIGHT"

        if not regions["LEFT"]:
            return "MOVE LEFT"

        if not regions["RIGHT"]:
            return "MOVE RIGHT"

        return "STOP"

    
    #STABILITY
    
    def stable_output(self, new):

        self.history.append(new)

        if len(self.history) > self.history_size:
            self.history.pop(0)

        counts = {}
        for item in self.history:
            counts[item] = counts.get(item, 0) + 1

        best = max(counts, key=counts.get)

        if counts[best] >= self.stable_threshold:
            if best != self.last_output:
                self.last_output = best
                return best

        return None

    
    #RUN
    
    def run(self):

        while True:

            ret, frame = self.cap.read()

            if not ret:
                print("🎬 Restarting video...")
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                continue

            frame = cv2.resize(frame, (self.width, self.height))

            #ZONE MASKS
            walkable, transition, obstacle = self.build_zone_masks(frame)

            #DRAW
            output = self.draw_masks(frame, walkable, transition, obstacle)

            #LOGIC
            regions = self.analyze(walkable, obstacle)
            raw = self.decide(regions)

            stable = self.stable_output(raw)

            if stable:
                print("S", stable)

            # DISPLAY
            cv2.putText(output, raw, (10, 200),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                        (255, 255, 255), 2)

            if stable:
                cv2.putText(output, stable, (10, 230),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                            (0, 0, 255), 2)

            cv2.imshow("FEEDBACK SEGMENTATION", output)

            time.sleep(0.15)

            if cv2.waitKey(1) & 0xFF == 27:
                break

        self.cap.release()
        cv2.destroyAllWindows()



if __name__ == "__main__":

    system = FeedbackSegmentation()
    system.run()