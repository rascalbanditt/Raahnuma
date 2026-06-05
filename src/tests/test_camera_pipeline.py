# src/test_camera_pipeline.py

import cv2
import time
import numpy as np

from esp32_yolo import ESP32YOLO



#SEGMENTATION 

def segmentation_direction(mask):

    if mask is None:
        return {
            "direction": "UNKNOWN",
            "left_score": 0,
            "center_score": 0,
            "right_score": 0,
            "confidence": 0.0
        }

    h, w = mask.shape

    left_region = mask[:, :w//3]
    center_region = mask[:, w//3:2*w//3]
    right_region = mask[:, 2*w//3:]

    left_score = np.sum(left_region)
    center_score = np.sum(center_region)
    right_score = np.sum(right_region)

    direction = "STOP"

    if center_score > max(left_score, right_score):
        direction = "CENTER"

    elif left_score > right_score:
        direction = "LEFT"

    elif right_score > left_score:
        direction = "RIGHT"

    confidence = max(
        left_score,
        center_score,
        right_score
    ) / (mask.shape[0] * mask.shape[1] / 3)

    return {
        "direction": direction,
        "left_score": round(left_score / 1000, 2),
        "center_score": round(center_score / 1000, 2),
        "right_score": round(right_score / 1000, 2),
        "confidence": round(confidence, 2)
    }



#FUSION

def fuse_navigation(seg_data, detections, semantic_mode=False):

    
    #NAVIGATION MODE:
    #ONLY segmentation controls pathing
    
    if not semantic_mode:
        return seg_data["direction"], None

    
    #OBJECT DETECTION MODE:
    #Largest object only
    
    primary_object = None
    largest_area = 0

    for det in detections:

        x1, y1, x2, y2 = det["bbox"]

        area = (x2 - x1) * (y2 - y1)

        if area > largest_area:
            largest_area = area
            primary_object = det

    return "STOP", primary_object


def main():

    print("=" * 60)
    print("RAAHNUMA CAMERA + SEGMENTATION + OBJECT TEST")
    print("15s Navigation Mode + 10s Object Detection Mode")
    print("ESC to quit")
    print("=" * 60)

    camera = ESP32YOLO()

    last_report = time.time()
    start_time = time.time()

    while True:

        frame, detections, seg_mask, frame_conf = camera.get_detections()

        if frame is None:
            continue

        display = frame.copy()

        #MANUAL test mode switch
        elapsed = (time.time() - start_time) % 25

        if elapsed < 15:
            semantic_mode = False
        else:
            semantic_mode = True

        mode_text = (
            "OBJECT DETECTION MODE"
            if semantic_mode
            else "NAVIGATION MODE"
        )

        
        # SEGMENTATION

        seg_data = segmentation_direction(seg_mask)

        #Only overlay segmentation in navigation mode
        if seg_mask is not None and not semantic_mode:

            overlay = np.zeros_like(frame)

            #Green = walkable
            overlay[seg_mask == 1] = (0, 255, 0)

            display = cv2.addWeighted(
                display,
                0.7,
                overlay,
                0.3,
                0
            )

        
        #REGION SPLIT VISUALIZATION
        
        h, w = display.shape[:2]

        cv2.line(display, (w//3, 0), (w//3, h), (255, 0, 0), 2)
        cv2.line(display, (2*w//3, 0), (2*w//3, h), (255, 0, 0), 2)

        
        #FUSION
        
        nav_command, primary_warning = fuse_navigation(
            seg_data,
            detections,
            semantic_mode
        )

        
        #YOLO DRAWING ONLY IN OBJECT MODE
        
        if semantic_mode:

            for det in detections:

                x1, y1, x2, y2 = det["bbox"]

                color = (0, 0, 255)

                cv2.rectangle(
                    display,
                    (x1, y1),
                    (x2, y2),
                    color,
                    2
                )

                label = (
                    f"{det['class']} "
                    f"{det['region']}"
                )

                cv2.putText(
                    display,
                    label,
                    (x1, max(y1 - 10, 20)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    color,
                    2
                )

        
        #NAVIGATION TEXT
        
        nav_text_map = {
            "CENTER": "MOVE FORWARD",
            "LEFT": "MOVE LEFT",
            "RIGHT": "MOVE RIGHT",
            "STOP": "STOP"
        }

        if semantic_mode:
            nav_text = "OBJECT DETECTION"
        else:
            nav_text = nav_text_map.get(
                nav_command,
                "UNKNOWN"
            )

        
        #DISPLAY TEXT
        
        cv2.putText(
            display,
            f"NAV: {nav_text}",
            (20, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 255),
            2
        )

        cv2.putText(
            display,
            f"FRAME CONF: {frame_conf:.2f}",
            (20, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        #Object mode: only dominant object
        if semantic_mode and primary_warning:

            cv2.putText(
                display,
                (
                    f"SEEING: "
                    f"{primary_warning['class']} "
                    f"({primary_warning['region']})"
                ),
                (20, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2
            )

        cv2.putText(
            display,
            mode_text,
            (20, 120),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        
        #TERMINAL REPORT
        
        if time.time() - last_report > 0.5:

            print("\n" + "=" * 60)
            print("CAMERA PIPELINE STATUS")
            print(f"MODE: {mode_text}")
            print(f"Frame Confidence: {frame_conf:.2f}")

            # ---------------- NAVIGATION ----------------
            if not semantic_mode:

                print("\n--- SEGMENTATION ---")
                print(
                    f"LEFT: {seg_data['left_score']} | "
                    f"CENTER: {seg_data['center_score']} | "
                    f"RIGHT: {seg_data['right_score']}"
                )

                print(
                    f"Safe Path: {seg_data['direction']} | "
                    f"Seg Confidence: {seg_data['confidence']}"
                )

                print("\n--- YOLO DETECTIONS ---")
                print("Suppressed during navigation mode")

                print("\n--- FINAL DECISION ---")
                print(f"NAVIGATION: {nav_text}")

            #obj detection

            else:

                print("\n--- SEGMENTATION ---")
                print("Suppressed during object detection mode")

                print("\n--- YOLO DETECTIONS ---")

                if primary_warning:

                    print(
                        f"PRIMARY OBJECT: "
                        f"{primary_warning['class']} | "
                        f"POSITION: {primary_warning['region']} | "
                        f"CONF: {primary_warning['conf']:.2f}"
                    )

                else:
                    print("No dominant object detected")

                print("\n--- FINAL DECISION ---")
                print("MODE: OBJECT DETECTION")

                if primary_warning:
                    print(
                        f"SEEING: "
                        f"{primary_warning['class']} | "
                        f"{primary_warning['region']}"
                    )

            print("=" * 60)

            last_report = time.time()

        
        #DISPLAY
        
        cv2.imshow(
            "RAAHNUMA CAMERA PIPELINE",
            display
        )

        key = cv2.waitKey(1)

        if key == 27:
            break

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()