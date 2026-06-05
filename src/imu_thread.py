# src/imu_thread.py

import threading
import time
import numpy as np

from imu_head import HeadIMU



class IMUThread(threading.Thread):

    def __init__(self, state):

        super().__init__()

        self.head = HeadIMU()
        

        self.state = state
        self.daemon = True
        self.head_yaw_offset = 0.0

        #CALIBRATION 
        self.calibrated = False

        self.neutral_head_yaw = 0.0
        self.neutral_head_pitch = 0.0
        self.neutral_body_yaw = 0.0

        self.prev_body_yaw = 0.0
                #CALIBRATION BUFFEr
        self.calibration_samples = []
        self.calibration_start = None



    def calibrate(self, head_data):

        current_time = time.time()

        if self.calibration_start is None:
            self.calibration_start = current_time
            print("Starting IMU calibration... Keep head forward.")

        self.calibration_samples.append({
            "head_yaw": head_data["yaw"],
            "head_pitch": head_data["pitch"],
        
        })

        #collect for around 3 seconds
        if current_time - self.calibration_start < 3.0:
            print(f"Calibrating... {round(current_time - self.calibration_start,1)}s")
            return False

        #average calibration
        self.neutral_head_yaw = np.mean(
            [s["head_yaw"] for s in self.calibration_samples]
        )

        self.neutral_head_pitch = np.mean(
            [s["head_pitch"] for s in self.calibration_samples]
        )

        
    

        self.calibrated = True
        self.state.calibrated = True

        print("IMU calibration complete")
        print(
            f"Neutral Head Yaw: {self.neutral_head_yaw:.2f} | "
            f"Pitch: {self.neutral_head_pitch:.2f} | "

        )

        return True
    #HEAD SCAN
    def get_scan_direction(self, head_yaw):

        
        delta = head_yaw - self.neutral_head_yaw
        #FIX for YAW WRAPAROUND based on real time values
        if delta > 180:
            delta -= 360
        elif delta < -180:
            delta += 360
        

        if delta < -15:
            return "RIGHT"

        elif delta > 15:
            return "LEFT"

        else:
            return "CENTER"

   
    #MAIN LOOP
    def run(self):

        while True:

            head_data = self.head.read_orientation()
    

            #FIRST CALIBRATION 
            if (
                not self.calibrated
                and head_data["pi_timestamp"] is not None
          
            ):
                self.calibrate(head_data)

            #BLOCK UNTIL CALIBRATEd
            if not self.calibrated:
                time.sleep(0.02)
                continue

            #HEAD 
            scan_direction = self.get_scan_direction(
                head_data["yaw"]
            )

            

            #SHARED STATE
            with self.state.lock:

                #HEAD
                self.state.head_q = head_data["quaternion"]
                self.state.head_yaw = head_data["yaw"]
                self.state.head_pitch = head_data["pitch"]

                self.state.head_timestamp = head_data["pi_timestamp"]


                
                self.state.neutral_head_yaw = self.neutral_head_yaw
                self.state.neutral_head_pitch = self.neutral_head_pitch
                self.state.neutral_body_yaw = self.neutral_body_yaw

                #SEMANTIC OUTPUT
                self.state.scan_direction = scan_direction
        

                #SYSTEM
                
            delta_yaw = head_data["yaw"] - self.neutral_head_yaw
          

           
            time.sleep(0.02)   #50 Hz