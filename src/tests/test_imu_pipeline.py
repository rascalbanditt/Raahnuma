# test_imu_pipeline.py

import time
from shared_state import SharedState
from imu_thread import IMUThread


def main():

    #  SHARED STATE 
    state = SharedState()

    #  START THREAD 
    imu_thread = IMUThread(state)
    imu_thread.start()

    #  SEMANTIC MODE TRACKING 
    stable_start = None
    semantic_trigger = False
    prev_scan = None


    print("RAAHNUMA IMU Fusion Test")
    print("Head IMU = Port 5006")
    print("Body IMU = Port 5005")
    print("Press Ctrl+C to stop")


    while True:

        with state.lock:

            head_yaw = state.head_yaw
            head_pitch = state.head_pitch
          

            scan = state.scan_direction
            turning = state.turning_state

            head_ts = state.head_timestamp
        
            calibrated = state.calibrated

        
        # TIMESTAMP AGE
        
        now = time.time()

        head_age = None


        if head_ts is not None:
            head_age = now - head_ts


        
        # SEMANTIC MODE TRIGGER
        # Trigger when user keeps gaze stable for >5 sec
        
        if scan == prev_scan and scan == "CENTER":

            if stable_start is None:
                stable_start = time.time()

            elif time.time() - stable_start > 5:
                semantic_trigger = True

        else:
            stable_start = None
            semantic_trigger = False

        prev_scan = scan

        
        # OUTPUT
        

        print(
            f"Calibration: {'COMPLETE' if calibrated else 'WAITING'}"
        )

        print(
            f"Head Timestamp Age: "
            f"{head_age:.3f}s"
            if head_age is not None
            else "Head Timestamp: None"
        )

 

        print("\n--- HEAD IMU ---")
        print(f"Yaw   : {head_yaw:.2f}°")
        print(f"Pitch : {head_pitch:.2f}°")
        print(f"Scan  : {scan}")

        
        # HEALTH CHECK
        
        if head_ts is not None and head_age < 0.3:
            print(" Head IMU active")
        else:
            print("Head IMU stale or missing")

    

        
        # CONTEXT INTERPRETATION
        
        print("\nINTERPRETATION")

        if scan == "LEFT":
            print("User is looking LEFT")

        elif scan == "RIGHT":
            print("User is looking RIGHT")

        elif scan == "DOWN":
            print("User is looking DOWN")

        else:
            print("User is looking FORWARD")

        if turning == "TURNING_LEFT":
            print("User body turning LEFT")

        elif turning == "TURNING_RIGHT":
            print("User body turning RIGHT")

        else:
            print("User body facing STRAIGHT")

        
        # SYSTEM MODE
        
        print("\nSYSTEM MODE")

        if semantic_trigger:
            print("SEMANTIC MODE TRIGGERED")
            print("Reason: Stable forward gaze >5 seconds")

        else:
            print("NAVIGATION MODE ACTIVE")



        time.sleep(0.5)


if __name__ == "__main__":
    main()