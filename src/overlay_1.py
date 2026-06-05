import os
import csv
import time
import bisect
import cv2
import numpy as np

from shared_state import SharedState
from camera_thread import ESP32YOLO
from decision_engine import DecisionEngine


# =====================================================
# INPUT FILES
# =====================================================
VIDEO_PATH = "recordings/lina_workable.avi"
CSV_PATH = "recordings/lina_workable_log.csv"

OUTPUT_PATH = "recordings/lina_workable_recomputed_decision_overlay.avi"
OUTPUT_DECISION_CSV = "recordings/lina_workable_recomputed_decision_log.csv"


# =====================================================
# IMPORTANT SYNC CONTROL
# =====================================================
# If TOF display appears too early compared to video, use NEGATIVE value.
# Example: SENSOR_TIME_OFFSET_SEC = -0.5
#
# If TOF display appears too late compared to video, use POSITIVE value.
# Example: SENSOR_TIME_OFFSET_SEC = 0.5
SENSOR_TIME_OFFSET_SEC = 0.0

# If video metadata FPS is wrong, manually override it.
# Try 10, 15, 20, or 30 depending on how you recorded.
MANUAL_FPS = None
# MANUAL_FPS = 10.0


# =====================================================
# CSV HELPERS
# =====================================================
def safe_float(value, default=0.0):
    try:
        if value is None or value == "":
            return default
        return float(value)
    except Exception:
        return default


def safe_text(value, default=""):
    if value is None:
        return default
    return str(value)


def load_log(csv_path):
    rows = []

    with open(csv_path, "r", newline="") as f:
        reader = csv.DictReader(f)

        for row in reader:
            rows.append(row)

    if len(rows) == 0:
        raise RuntimeError("CSV log is empty.")

    start_time = safe_float(rows[0].get("time"), 0.0)

    elapsed_times = []
    for row in rows:
        t = safe_float(row.get("time"), start_time)
        elapsed_times.append(t - start_time)

    return rows, elapsed_times


def nearest_log_row(rows, elapsed_times, video_time):
    target_time = video_time + SENSOR_TIME_OFFSET_SEC

    idx = bisect.bisect_left(elapsed_times, target_time)

    if idx <= 0:
        return rows[0]

    if idx >= len(rows):
        return rows[-1]

    before = idx - 1
    after = idx

    if abs(elapsed_times[before] - target_time) <= abs(elapsed_times[after] - target_time):
        return rows[before]

    return rows[after]


# =====================================================
# SAME TOF RISK LOGIC AS tof_thread.py
# =====================================================
def center_risk_score(mm):
    if mm is None or mm <= 0:
        return 0.0

    if mm <= 500:
        return 1.0

    elif mm <= 800:
        return 0.85

    elif mm <= 1200:
        return 0.45

    else:
        return 0.10


def side_risk_score(mm):
    if mm is None or mm <= 0:
        return 0.0

    if mm <= 300:
        return 1.0

    elif mm <= 600:
        return 0.85

    elif mm <= 1000:
        return 0.45

    else:
        return 0.10


# =====================================================
# VISUALIZATION
# =====================================================
def draw_visualization(state, result):
    if state.frame is None:
        return None

    frame = state.frame.copy()
    h, w = frame.shape[:2]

    # =====================================================
    # SEGMENTATION OVERLAY
    # =====================================================
    if state.segmentation_mask is not None:
        mask = state.segmentation_mask

        if mask.shape[:2] != frame.shape[:2]:
            mask = cv2.resize(
                mask.astype(np.uint8),
                (w, h),
                interpolation=cv2.INTER_NEAREST
            )

        overlay = np.zeros_like(frame)
        overlay[mask == 1] = (0, 255, 0)

        frame = cv2.addWeighted(frame, 0.7, overlay, 0.3, 0)

    # =====================================================
    # 3-WAY REGION SPLIT
    # =====================================================
    cv2.line(frame, (w // 3, 0), (w // 3, h), (255, 255, 255), 2)
    cv2.line(frame, (2 * w // 3, 0), (2 * w // 3, h), (255, 255, 255), 2)

    # =====================================================
    # OBJECT DETECTION BOXES
    # =====================================================
    if state.detections:
        for det in state.detections:
            x1, y1, x2, y2 = det["bbox"]

            cls = det.get("class", "unknown")
            conf = det.get("conf", 0.0)

            x1 = int(x1)
            y1 = int(y1)
            x2 = int(x2)
            y2 = int(y2)

            color = (0, 0, 255)

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)

            cv2.putText(
                frame,
                f"{cls} {conf:.2f}",
                (x1, max(y1 - 10, 20)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                2
            )

    # =====================================================
    # HUD TEXT
    # NAV AND SCAN REMOVED
    # =====================================================
    cv2.putText(
        frame,
        f"MODE: {result.get('mode', 'UNKNOWN')}",
        (20, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 255, 255),
        2
    )

    cv2.putText(
        frame,
        f"PRIMARY: {result.get('primary_warning', '')}",
        (20, 70),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 255),
        2
    )

    cv2.putText(
        frame,
        f"FSM: {result.get('fsm_state', '')}",
        (20, 105),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        2
    )

    cv2.putText(
        frame,
        f"CONF: {result.get('confidence', 0.0):.2f}",
        (20, 140),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (255, 255, 255),
        2
    )

    # =====================================================
    # TOF HUD FROM CSV LOG
    # =====================================================
    cv2.putText(
        frame,
        f"L: {state.left_distance:.1f}",
        (10, h - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (255, 255, 255),
        1
    )

    cv2.putText(
        frame,
        f"C: {state.center_distance:.1f}",
        (w // 3 + 10, h - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (255, 255, 255),
        1
    )

    cv2.putText(
        frame,
        f"R: {state.right_distance:.1f}",
        (2 * w // 3 + 10, h - 20),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (255, 255, 255),
        1
    )

    if result.get("mode") == "OBJECT_DETECTION":
        cv2.putText(
            frame,
            "OBJECT QUERY ACTIVE",
            (w - 260, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 0, 255),
            2
        )

    return frame


# =====================================================
# MAIN OFFLINE PROCESSING
# =====================================================
def main():
    if not os.path.exists(VIDEO_PATH):
        raise FileNotFoundError(f"Video not found: {VIDEO_PATH}")

    if not os.path.exists(CSV_PATH):
        raise FileNotFoundError(f"CSV not found: {CSV_PATH}")

    rows, elapsed_times = load_log(CSV_PATH)

    cap_info = cv2.VideoCapture(VIDEO_PATH)

    if not cap_info.isOpened():
        raise RuntimeError(f"Could not open video: {VIDEO_PATH}")

    fps = cap_info.get(cv2.CAP_PROP_FPS)

    if MANUAL_FPS is not None:
        fps = MANUAL_FPS

    if fps <= 0:
        fps = 10.0

    total_frames = int(cap_info.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(cap_info.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap_info.get(cv2.CAP_PROP_FRAME_HEIGHT))

    cap_info.release()

    print("Input video:", VIDEO_PATH)
    print("Input CSV:", CSV_PATH)
    print("Output video:", OUTPUT_PATH)
    print("Output decision CSV:", OUTPUT_DECISION_CSV)
    print("FPS used:", fps)
    print("Sensor time offset:", SENSOR_TIME_OFFSET_SEC)
    print("Size:", width, "x", height)
    print("Frames:", total_frames)

    state = SharedState()
    engine = DecisionEngine()

    camera = ESP32YOLO()

    if hasattr(camera, "cap"):
        try:
            camera.cap.release()
        except Exception:
            pass

        camera.cap = cv2.VideoCapture(VIDEO_PATH)

        if not camera.cap.isOpened():
            raise RuntimeError(f"ESP32YOLO could not open video file: {VIDEO_PATH}")
    else:
        raise RuntimeError(
            "ESP32YOLO object has no 'cap' attribute. "
            "Modify camera_thread.py so ESP32YOLO uses self.cap."
        )

    fourcc = cv2.VideoWriter_fourcc(*"XVID")

    w_even = width if width % 2 == 0 else width - 1
    h_even = height if height % 2 == 0 else height - 1

    writer = cv2.VideoWriter(
        OUTPUT_PATH,
        fourcc,
        fps,
        (w_even, h_even)
    )

    if not writer.isOpened():
        raise RuntimeError("Could not open output video writer.")

    decision_csv = open(OUTPUT_DECISION_CSV, "w", newline="")
    csv_writer = csv.writer(decision_csv)

    csv_writer.writerow([
        "frame",
        "video_time",
        "tof_L",
        "tof_C",
        "tof_R",
        "risk_L",
        "risk_C",
        "risk_R",
        "scan",
        "yaw",
        "mode",
        "fsm",
        "primary_warning",
        "safe_direction",
        "confidence"
    ])

    frame_idx = 0

    try:
        while True:
            # =====================================================
            # RUN MODELS ON RAW VIDEO FRAME
            # =====================================================
            frame, detections, seg_mask, frame_conf = camera.get_detections()

            if frame is None:
                break

            frame = frame[:h_even, :w_even]

            # =====================================================
            # MATCH SENSOR CSV ROW TO VIDEO TIME
            # =====================================================
            video_time = frame_idx / fps

            row = nearest_log_row(
                rows,
                elapsed_times,
                video_time
            )

            tof_l = safe_float(row.get("tof_L"), -1.0)
            tof_c = safe_float(row.get("tof_C"), -1.0)
            tof_r = safe_float(row.get("tof_R"), -1.0)

            scan = safe_text(row.get("scan"), "CENTER")
            yaw = safe_float(row.get("yaw"), 0.0)

            left_risk = side_risk_score(tof_l)
            center_risk = center_risk_score(tof_c)
            right_risk = side_risk_score(tof_r)

            now = time.time()

            # =====================================================
            # UPDATE STATE FOR DECISION ENGINE
            # =====================================================
            with state.lock:
                state.frame = frame
                state.detections = detections
                state.segmentation_mask = seg_mask
                state.frame_confidence = frame_conf

                state.left_distance = tof_l
                state.center_distance = tof_c
                state.right_distance = tof_r

                state.left_risk = left_risk
                state.center_risk = center_risk
                state.right_risk = right_risk

                state.scan_direction = scan
                state.head_yaw = yaw
                state.head_pitch = 0.0
                state.turning_state = "STRAIGHT"

                # These are real current timestamps only to satisfy freshness checks.
                # Offline synchronization is handled by video_time + CSV elapsed time.
                state.frame_timestamp = now
                state.tof_timestamp = now
                state.head_timestamp = now

            # =====================================================
            # RUN FINAL DECISION ENGINE
            # =====================================================
            output = engine.compute(state)

            # =====================================================
            # SAVE RECOMPUTED DECISION LOG
            # =====================================================
            csv_writer.writerow([
                frame_idx,
                video_time,
                tof_l,
                tof_c,
                tof_r,
                left_risk,
                center_risk,
                right_risk,
                scan,
                yaw,
                output.get("mode", ""),
                output.get("fsm_state", ""),
                output.get("primary_warning", ""),
                output.get("safe_direction", ""),
                output.get("confidence", 0.0)
            ])

            # =====================================================
            # DEBUG
            # =====================================================
            if frame_idx % 10 == 0:
                print("\n======================================", flush=True)
                print(f"FRAME: {frame_idx}/{total_frames}", flush=True)
                print(f"VIDEO TIME: {video_time:.2f}s", flush=True)
                print(f"TOF: L={tof_l:.1f} C={tof_c:.1f} R={tof_r:.1f}", flush=True)
                print(f"RISK: L={left_risk:.2f} C={center_risk:.2f} R={right_risk:.2f}", flush=True)
                print(f"MODE: {output.get('mode')} | FSM: {output.get('fsm_state')}", flush=True)
                print(f"PRIMARY: {output.get('primary_warning')}", flush=True)
                print(f"SAFE: {output.get('safe_direction')}", flush=True)
                print(f"CONF: {output.get('confidence')}", flush=True)
                print("======================================", flush=True)

            # =====================================================
            # DRAW AND SAVE OVERLAY
            # =====================================================
            overlay_frame = draw_visualization(state, output)

            if overlay_frame is not None:
                overlay_frame = overlay_frame[:h_even, :w_even]
                writer.write(overlay_frame)

            frame_idx += 1

    finally:
        writer.release()
        decision_csv.close()

        if hasattr(camera, "cap"):
            camera.cap.release()

        print("\nDone.")
        print("Saved video:", OUTPUT_PATH)
        print("Saved recomputed decision CSV:", OUTPUT_DECISION_CSV)


if __name__ == "__main__":
    main()