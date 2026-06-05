# src/test_stairnet.py

import cv2
from stairnet import StairNet

stairnet = StairNet()

cap = cv2.VideoCapture("http://10.42.0.145:81/stream")
cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

while True:

    ret, frame = cap.read()

    if not ret:
        continue

    result = stairnet.infer(frame)

    cls = result["class"]
    conf = result["confidence"]


    labels = ["NO_STAIRS", "STAIRS"]

    if cls < len(labels):
        label = labels[cls]
    else:
        label = f"Class {cls}"

    text = f"{label} ({conf:.2f})"


    cv2.putText(frame, text, (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1,
                (0, 255, 0), 2)


    cv2.imshow("STAIRNET", frame)


    if cv2.waitKey(1) == 27:
        break


cap.release()
cv2.destroyAllWindows()