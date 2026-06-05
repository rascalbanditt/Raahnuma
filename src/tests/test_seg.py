# test_seg.py

import cv2
import numpy as np
from segmentation import WalkableSegmentationONNX


seg = WalkableSegmentationONNX()

#esp32 stream
cap = cv2.VideoCapture("http://10.42.0.145:81/stream")

if not cap.isOpened():
    print("Failed to open stream")
    exit()

while True:
    ret, frame = cap.read()

    if not ret:
        print("Stream lost")
        continue

    mask = seg.infer(frame)

    if mask is None:
        blended = frame.copy()

        cv2.putText(
            blended,
            "NO DETECTION",
            (20, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (255, 255, 255),
            2
        )

        cv2.imshow("OUTPUT", blended)

        if cv2.waitKey(1) == 27:
            break

        continue

    #Green overlay for walkable
    overlay = np.zeros_like(frame)

    #Walkable = green
    overlay[mask == 1] = (0, 255, 0)

    blended = cv2.addWeighted(
        frame,
        0.7,
        overlay,
        0.3,
        0
    )

    #direction logic
    h, w = mask.shape

    left_region = mask[:, :w//3]
    center_region = mask[:, w//3:2*w//3]
    right_region = mask[:, 2*w//3:]

    left_score = np.sum(left_region)
    center_score = np.sum(center_region)
    right_score = np.sum(right_region)

    direction = "STOP"

    if center_score > max(left_score, right_score):
        direction = "FORWARD"
    elif left_score > right_score:
        direction = "LEFT"
    elif right_score > left_score:
        direction = "RIGHT"

    cv2.putText(
        blended,
        f"DIR: {direction}",
        (20, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (255, 255, 255),
        2
    )

    cv2.imshow("OUTPUT", blended)

    if cv2.waitKey(1) == 27:
        break

cap.release()
cv2.destroyAllWindows()