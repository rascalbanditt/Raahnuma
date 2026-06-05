# src/decision_engine.py

import time
import numpy as np


class DecisionEngine:

    def __init__(self):

        
        # TIMING + SYNCHRONIZATION
        
        self.max_sync_window = 0.10   # strict camera-head sync
        self.max_stale = {
            "vision": 0.50,
            "tof": 0.25,
            "imu": 0.25
        }

        
        # WEIGHTS
        # Segmentation dominates navigation
        # YOLO minimal unless semantic mode
        
        self.weights = {
            "tof": 0.40,
            "segmentation": 0.40,
            "yolo": 0.05,
            "imu": 0.15
        }

        
        # MEMORY
        
        self.last_safe_direction = "CENTER"

        
        # OBJECT PRIORITY
        
        self.high_priority_objects = {
            "person": 1.0,
            "chair": 0.8,
            "table": 0.7,
            "wall": 0.9,
            "stairs": 1.0,
            "door": 0.3,
            "pole": 0.9,
            "car": 1.0,
            "bus": 1.0
        }

        
        # SEMANTIC MODE TRACKING
        
        self.stable_gaze_start = None
        self.prev_scan = None
        self.prev_head_yaw = None
        self.stable_yaw_reference = None
        
        # QUERY GESTURE STATE
        
        self.query_gesture_armed = False
        self.query_hold_start = None
        self.object_mode_active = False
        self.object_mode_start_time = None
        self.object_mode_last_seen = None
        self.object_mode_gaze_direction = None

    
    # SENSOR FRESHNESS
    
    def sensor_freshness(self, state):

        now = time.time()

        freshness = {
            "vision": False,
            "tof": False,
            "imu": False
        }

        if (
            state.frame_timestamp is not None and
            now - state.frame_timestamp < self.max_stale["vision"]
        ):
            freshness["vision"] = True

        if (
            state.tof_timestamp is not None and
            now - state.tof_timestamp < self.max_stale["tof"]
        ):
            freshness["tof"] = True

        if (
            state.head_timestamp is not None and
            now - state.head_timestamp < self.max_stale["imu"]
            
        ):
            freshness["imu"] = True

        return freshness

    
    # TIMESTAMP DEBUG
    
    def timestamp_debug(self, state):

        now = time.time()

        camera_age = (
            round(now - state.frame_timestamp, 3)
            if state.frame_timestamp else None
        )

        tof_age = (
            round(now - state.tof_timestamp, 3)
            if state.tof_timestamp else None
        )

        head_age = (
            round(now - state.head_timestamp, 3)
            if state.head_timestamp else None
        )

        
        head_camera_delta = None

        if (
            state.frame_timestamp is not None and
            state.head_timestamp is not None
        ):
            head_camera_delta = round(
                abs(state.frame_timestamp - state.head_timestamp),
                3
            )

        return {
            "camera_age": camera_age,
            "tof_age": tof_age,
            "head_age": head_age,
            "head_camera_delta": head_camera_delta
        }

    
    # SYNC CHECK
    
    def synchronized(self, state):

        if (
            state.frame_timestamp is None or
            state.head_timestamp is None
        ):
            return False

        delta = abs(
            state.frame_timestamp -
            state.head_timestamp
        )

        return delta < self.max_sync_window

    
    # SEMANTIC TRIGGER
    
    def semantic_trigger(self, state):

        
        # TOF EMERGENCY TRIGGER
        
        tof_trigger = (
            state.left_risk >= 0.8 and
            state.center_risk >= 0.95 and
            state.right_risk >= 0.8
        )

        head_yaw = getattr(state, "head_yaw", None)

        if head_yaw is None:
            return tof_trigger

        
        # REQUIRE STABLE GAZE IN ANY SCAN REGION
        # LEFT / CENTER / RIGHT all allowed
        
        if state.scan_direction in ["LEFT", "CENTER", "RIGHT"]:

            if self.prev_scan != state.scan_direction:
                self.prev_scan = state.scan_direction
                self.stable_yaw_reference = head_yaw
                self.query_hold_start = time.time()
                return tof_trigger

            if self.stable_yaw_reference is None:
                self.stable_yaw_reference = head_yaw
                self.query_hold_start = time.time()
                return tof_trigger

            # ---------------- FIX WRAPAROUND ----------------
            yaw_delta = head_yaw - self.stable_yaw_reference
            if yaw_delta > 180:
                yaw_delta -= 360
            elif yaw_delta < -180:
                yaw_delta += 360

            yaw_delta = abs(yaw_delta)

            # ---------------- HOLD LOGIC ----------------
            if yaw_delta < 3:
                if (
                    self.query_hold_start is not None and
                    time.time() - self.query_hold_start > 5
                ):
                    self.object_mode_gaze_direction = state.scan_direction
                    return True
            else:
                # reset if head moved too much
                self.stable_yaw_reference = head_yaw
                self.query_hold_start = time.time()

        else:
            # invalid / unknown scan direction cancels hold
            self.prev_scan = None
            self.query_hold_start = None
            self.stable_yaw_reference = None

        return tof_trigger

    
    # SEGMENTATION ANALYSIS
    
    def analyze_segmentation(self, seg_mask):

        if seg_mask is None:
            return {
                "left": 0.3,
                "center": 0.3,
                "right": 0.3,
                "best_path": "CENTER",
                "blocked": True,
                "confidence": 0.2
            }

        h, w = seg_mask.shape

        left = seg_mask[:, :w//3]
        center = seg_mask[:, w//3:2*w//3]
        right = seg_mask[:, 2*w//3:]

        left_ratio = np.mean(left == 1)
        center_ratio = np.mean(center == 1)
        right_ratio = np.mean(right == 1)

        scores = {
            "LEFT": left_ratio,
            "CENTER": center_ratio,
            "RIGHT": right_ratio
        }

        best_path = max(scores, key=scores.get)

        blocked = all(score < 0.20 for score in scores.values())

        return {
            "left": left_ratio,
            "center": center_ratio,
            "right": right_ratio,
            "best_path": best_path,
            "blocked": blocked,
            "confidence": max(scores.values())
        }

    
    # YOLO ANALYSIS
    
    def analyze_detections(self, detections, frame_width):

        risks = {
            "LEFT": 0.0,
            "CENTER": 0.0,
            "RIGHT": 0.0
        }

        primary_object = None
        largest_area = 0

        if detections is None:
            return risks, None

        for det in detections:

            cls = det.get("class", "unknown")
            conf = det.get("conf", 0.3)

            x1, y1, x2, y2 = det["bbox"]

            center_x = (x1 + x2) / 2
            area = (x2 - x1) * (y2 - y1)

            if center_x < frame_width / 3:
                region = "LEFT"
            elif center_x < 2 * frame_width / 3:
                region = "CENTER"
            else:
                region = "RIGHT"

            base_danger = self.high_priority_objects.get(
                cls,
                0.5
            )

            danger = base_danger * conf

            risks[region] = max(
                risks[region],
                danger
            )

            if area > largest_area:
                largest_area = area
                primary_object = {
                    "class": cls,
                    "region": region,
                    "danger": danger,
                    "bbox_area": area
                }

        return risks, primary_object

    
    # TOF ANALYSIS
    
    def analyze_tof(self, state):

        return {
            "LEFT": state.left_risk if state.left_risk is not None else 0.0,
            "CENTER": state.center_risk if state.center_risk is not None else 0.0,
            "RIGHT": state.right_risk if state.right_risk is not None else 0.0
        }

    
    # IMU ANALYSIS
    
    def analyze_imu(self, state):

        return {
            "scan_direction": getattr(state, "scan_direction", "CENTER"),
            "turning_state": getattr(state, "turning_state", "STRAIGHT"),
            "head_pitch": getattr(state, "head_pitch", 0.0)
        }

    
    # MAIN COMPUTE
    
    def compute(self, state):

        freshness = self.sensor_freshness(state)
        timestamp_info = self.timestamp_debug(state)

        
        # FAILSAFE
        
        if not freshness["tof"]:
            return {
                "mode": "FAILSAFE",
                "safe_direction": "STOP",
                "primary_warning": "Sensor confidence low",
                "fsm_state": "LOW_CONFIDENCE",
                "timestamps": timestamp_info
            }

        
        # SENSOR INPUTS
        
        tof = self.analyze_tof(state)

        seg = self.analyze_segmentation(
            getattr(state, "segmentation_mask", None)
        )

        yolo_risks, primary_object = self.analyze_detections(
            getattr(state, "detections", []),
            state.frame.shape[1]
            if state.frame is not None
            else 320
        )

        imu = self.analyze_imu(state)

        
        # OBJECT MODE STATE MACHINE
        

        trigger = self.semantic_trigger(state)

        # ---------------- ENTER OBJECT MODE ----------------
        if trigger and not self.object_mode_active:
            self.object_mode_active = True
            self.object_mode_start_time = time.time()
            self.object_mode_last_seen = time.time()
            
            if self.object_mode_gaze_direction is None:
                self.object_mode_gaze_direction = state.scan_direction

        if self.object_mode_active:

            # 🔥 EXIT WHEN THE HELD GAZE DIRECTION IS BROKEN
            if (
                self.object_mode_gaze_direction is None or
                state.scan_direction != self.object_mode_gaze_direction
            ):
                self.object_mode_active = False
                self.object_mode_gaze_direction = None
                self.query_hold_start = None
                self.stable_yaw_reference = None
                self.prev_scan = state.scan_direction

            else:
                # ---------------- OBJECT MODE OUTPUT ----------------
                if primary_object:
                    return {
                        "mode": "OBJECT_DETECTION",
                        "safe_direction": "CENTER",
                        "primary_warning": f"{primary_object['class']} ahead",
                        "secondary_warning": None,
                        "confidence": primary_object["danger"],
                        "fsm_state": "OBJECT_QUERY",
                        "timestamps": timestamp_info,
                        "yolo_primary": primary_object
                    }

                return {
                    "mode": "OBJECT_DETECTION",
                    "safe_direction": "CENTER",
                    "primary_warning": "Scanning...",
                    "confidence": 0.0,
                    "fsm_state": "OBJECT_QUERY",
                    "timestamps": timestamp_info
                }

        
        # EMERGENCY STOP
        # Use TOF, but allow segmentation to prevent false STOP
        

        tof_all_high = (
            tof["LEFT"] >= 0.8 and
            tof["CENTER"] >= 0.8 and
            tof["RIGHT"] >= 0.8
        )

        seg_center_walkable = seg["center"] >= 0.30

        seg_any_walkable = (
            seg["left"] >= 0.30 or
            seg["center"] >= 0.30 or
            seg["right"] >= 0.30
        )

        # All blocked only if TOF says all blocked AND segmentation sees no walkable floor.
        all_blocked = (
            tof_all_high and
            not seg_any_walkable
        )

        # Center emergency now only happens when center risk is truly extreme.
        # With the new center_risk_score(), this means roughly <= 500 mm.
        center_emergency = tof["CENTER"] >= 0.95

        # If center TOF says emergency but segmentation clearly sees center floor,
        # downgrade the emergency unless the center distance is truly close.
        center_distance = getattr(state, "center_distance", None)

        if (
            center_emergency and
            seg_center_walkable and
            center_distance is not None and
            center_distance > 500
        ):
            center_emergency = False

        if center_emergency or all_blocked:

            if tof["LEFT"] < tof["RIGHT"]:
                direction = "LEFT"
            elif tof["RIGHT"] < tof["LEFT"]:
                direction = "RIGHT"
            else:
                direction = "STOP"

            emergency_conf = min(
                1.0,
                tof["CENTER"] + 0.2
            )

            return {
                "mode": "NAVIGATION",
                "safe_direction": direction,
                "primary_warning": "Immediate obstacle ahead",
                "secondary_warning": (
                    f"{primary_object['class']} ahead"
                    if primary_object else None
                ),
                "confidence": emergency_conf,
                "fsm_state": (
                    "STOP"
                    if direction == "STOP"
                    else f"AVOID_{direction}"
                ),
                "timestamps": timestamp_info
            }

        
        # NORMAL NAVIGATION FUSION
        
        scores = {}

        for region in ["LEFT", "CENTER", "RIGHT"]:

            tof_score = 1.0 - tof[region]
            seg_score = seg[region.lower()]
            yolo_score = 1.0 - yolo_risks[region]

            imu_bonus = 0.0

            if imu["scan_direction"] == region:
                imu_bonus += 0.15

            final_score = (
                self.weights["tof"] * tof_score +
                self.weights["segmentation"] * seg_score +
                self.weights["yolo"] * yolo_score +
                self.weights["imu"] * imu_bonus
            )

            scores[region] = final_score

        safe_direction = max(
            scores,
            key=scores.get
        )

        blocked = max(scores.values()) < 0.35

        if blocked:
            safe_direction = "STOP"

        reorient_required = False


        
        # WARNINGS
        
        if blocked:
            primary_warning = "Stop"
        elif safe_direction == "LEFT":
            primary_warning = "Move left"
        elif safe_direction == "RIGHT":
            primary_warning = "Move right"
        else:
            primary_warning = "Move forward"

        secondary_warning = None

        if (
            primary_object and
            primary_object["region"] == "CENTER" and
            primary_object["danger"] > 0.9
        ):
            secondary_warning = (
                f"{primary_object['class']} ahead"
            )

        
        # FSM
        
        if blocked:
            fsm_state = "STOP"
        elif reorient_required:
            fsm_state = "REORIENT"
        elif safe_direction == "CENTER":
            fsm_state = "NAVIGATE_FORWARD"
        else:
            fsm_state = f"AVOID_{safe_direction}"

        confidence = max(scores.values())

        if confidence > 0.5:
            self.last_safe_direction = safe_direction
        else:
            safe_direction = self.last_safe_direction

        return {
            "mode": "NAVIGATION",
            "safe_direction": safe_direction,
            "primary_warning": primary_warning,
            "secondary_warning": secondary_warning,
            "confidence": confidence,
            "blocked": blocked,
            "reorient_required": reorient_required,
            "fsm_state": fsm_state,
            "fusion_scores": scores,
            "tof": tof,
            "segmentation": seg,
            "imu": imu,
            "timestamps": timestamp_info
        }