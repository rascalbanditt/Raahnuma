#test_decision_engine.py is essentially the main.py loop
#for this entire project but nealty packed here
#as it calls all the threads, shared state, fsm and decision_engine
#to give final output
#as shown in the demo video and in testing
# - Camera live display window
# - Segmentation + YOLO overlay
# - FSM integration
# - Full brain behavior
# - Proper calibration state
# - White 3-way frame split
# - Live ToF L/C/R display
# - Scan display
# - Turning display
# - Head pitch debug

import os
import csv
import time
import cv2
import numpy as np

from shared_state import SharedState
from camera_thread import CameraThread
from tof_thread import ToFThread
from imu_thread import IMUThread
from camera_thread import ESP32YOLO
from decision_engine import DecisionEngine
from fsm import NavigationFSM


def draw_visualization(state, result):

    if state.frame is None:
        return

    frame = state.frame.copy()

    h, w = frame.shape[:2]

    
    # SEGMENTATION OVERLAY
    
    if state.segmentation_mask is not None:

        overlay = np.zeros_like(frame)

        overlay[state.segmentation_mask == 1] = (0, 255, 0)

        frame = cv2.addWeighted(
            frame,
            0.7,
            overlay,
            0.3,
            0
        )

    
    # 3-WAY REGION SPLIT
    
    cv2.line(
        frame,
        (w // 3, 0),
        (w // 3, h),
        (255, 255, 255),
        2
    )

    cv2.line(
        frame,
        (2 * w // 3, 0),
        (2 * w // 3, h),
        (255, 255, 255),
        2
    )

    
    # OBJECT DETECTION BOXES
    
    if state.detections:

        for det in state.detections:

            x1, y1, x2, y2 = det["bbox"]

            cls = det["class"]
            conf = det["conf"]

            color = (0, 0, 255)

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                color,
                2
            )

            cv2.putText(
                frame,
                f"{cls} {conf:.2f}",
                (x1, max(y1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )

    
    # HUD TEXT
    
    cv2.putText(
        frame,
        f"MODE: {result['mode']}",
        (20, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2
    )

    cv2.putText(
        frame,
        f"NAV: {result['safe_direction']}",
        (20, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2
    )

    cv2.putText(
        frame,
        f"PRIMARY: {result['primary_warning']}",
        (20, 90),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2
    )

    
    # IMU DEBUG
    
    cv2.putText(
        frame,
        f"SCAN: {state.scan_direction}",
        (20, 120),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 0),
        2
    )

   

    
    # TOF HUD
    
    cv2.putText(
        frame,
        f"L: {state.left_distance}",
        (10, h - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (255, 255, 255),
        1
    )

    cv2.putText(
        frame,
        f"C: {state.center_distance}",
        (w // 3 + 10, h - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (255, 255, 255),
        1
    )

    cv2.putText(
        frame,
        f"R: {state.right_distance}",
        (2 * w // 3 + 10, h - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (255, 255, 255),
        1
    )

    
    # OBJECT MODE VISIBILITY
    
    if result["mode"] == "OBJECT_DETECTION":

        cv2.putText(
            frame,
            "OBJECT QUERY ACTIVE",
            (w - 220, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 0, 255),
            2
        )


    return frame


# RECORDING SETUP

os.makedirs("recordings", exist_ok=True)

run_id = int(time.time())

raw_path = f"recordings/raw_{run_id}.mp4"
overlay_path = f"recordings/overlay_{run_id}.mp4"
csv_path = f"recordings/log_{run_id}.csv"

fourcc = cv2.VideoWriter_fourcc(*'mp4v')

raw_writer = None
overlay_writer = None

csv_file = open(csv_path, mode="w", newline="")
csv_writer = csv.writer(csv_file)

csv_writer.writerow([
    "time",
    "head_yaw",
    "head_pitch",
    "scan",
    "tof_left",
    "tof_center",
    "tof_right",
    "mode",
    "primary",
    "secondary",
    "confidence"
])

def main():

    import cv2, csv, os, time

    state = SharedState()

    camera = ESP32YOLO()
    imu = IMUThread(state)
    tof = ToFThread(state)

    decision_engine = DecisionEngine()

    imu.start()
    tof.start()

    #RECORDING
    os.makedirs("recordings", exist_ok=True)

    run_id = int(time.time())

    raw_path = f"recordings/raw_{run_id}.avi"
    overlay_path = f"recordings/overlay_{run_id}.avi"
    csv_path = f"recordings/log_{run_id}.csv"

    fourcc = cv2.VideoWriter_fourcc(*'XVID')


    raw_writer = None
    overlay_writer = None

    csv_file = open(csv_path, mode="w", newline="")
    csv_writer = csv.writer(csv_file)

    csv_writer.writerow([
        "time",
        "yaw",
        "scan",
        "tof_L",
        "tof_C",
        "tof_R",
        "mode",
        "fsm",
        "primary",
        "safe_direction",
        "confidence"
    ])

    print("🎥 Recording started...\n")
    
    write_fps = 2
    try:
        while True:

            

            #camera
            frame, detections, seg_mask, frame_conf = camera.get_detections()

            if frame is None:
                continue

            if raw_writer is None:
                h, w, _ = frame.shape
                w_even = w if w % 2 == 0 else w - 1
                h_even = h if h % 2 == 0 else h - 1
                raw_writer = cv2.VideoWriter(raw_path, fourcc, write_fps, (w_even, h_even))
                overlay_writer = cv2.VideoWriter(overlay_path, fourcc, write_fps, (w_even, h_even))
                print(f"Recording size: {w_even}x{h_even}", flush=True)
            frame_to_write = frame[:h_even, :w_even]

            raw_writer.write(frame_to_write)

            #state
            with state.lock:
                state.frame = frame
                state.detections = detections
                state.segmentation_mask = seg_mask
                state.frame_confidence = frame_conf
                state.frame_timestamp = time.time()

            #decision
            output = decision_engine.compute(state)

            #debug
            print("\n======================================", flush=True)
            print(f"MODE: {output.get('mode')} | FSM: {output.get('fsm_state')}", flush=True)
        
            print(f"TOF: L={getattr(state,'left_distance',0):.1f} "
                  f"C={getattr(state,'center_distance',0):.1f} "
                  f"R={getattr(state,'right_distance',0):.1f}", flush=True)
            print(f"PRIMARY: {output.get('primary_warning')}", flush=True)
            
            print(f"CONF: {output.get('confidence')}", flush=True)
            print("======================================", flush=True)

            #pverlay
            overlay_frame = draw_visualization(state, output)

            if overlay_frame is not None:
                overlay_writer.write(overlay_frame)

            #saving into csv
            csv_writer.writerow([
                time.time(),
                getattr(state, "head_yaw", 0),
                state.scan_direction,
                getattr(state, "left_distance", 0),
                getattr(state, "center_distance", 0),
                getattr(state, "right_distance", 0),
                output.get("mode"),
                output.get("fsm_state"),
                output.get("primary_warning"),
                output.get("safe_direction"),
                output.get("confidence")
            ])

            
    #for ssh remote logging
    except KeyboardInterrupt:
        print("\nStopping recording...")

    finally:
        if raw_writer:
            raw_writer.release()
        if overlay_writer:
            overlay_writer.release()

        csv_file.close()

        print("Saved recordings + logs")

if __name__ == "__main__":
    main()