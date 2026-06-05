# src/shared_state.py

import threading


class SharedState:

    def __init__(self):

        self.lock = threading.Lock()

        #camera
        self.frame = None
        self.detections = []
        self.segmentation_mask = None

        self.frame_timestamp = None
        self.frame_confidence = 0.0

        #tof
        self.left_distance = None
        self.center_distance = None
        self.right_distance = None

        self.left_risk = 0.0
        self.center_risk = 0.0
        self.right_risk = 0.0

        self.tof_timestamp = None

        #imu
        self.head_q = None


        self.head_yaw = 0.0
        self.head_pitch = 0.0


        self.scan_direction = "CENTER"
        self.turning_state = "STRAIGHT"

        self.head_timestamp = None

        #imu callibration
        self.neutral_head_yaw = None
        self.neutral_head_pitch = None
      

        #system
        self.calibrated = False