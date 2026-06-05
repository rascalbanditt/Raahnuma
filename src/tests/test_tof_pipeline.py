# test_tof_pipeline.py

import time
from shared_state import SharedState
from tof_thread import ToFThread


def main():

    #SHARED STATE 
    state = SharedState()

    #START TOF THREAD
    tof_thread = ToFThread(state)
    tof_thread.start()

   
    print("RAAHNUMA ToF Fusion Test")
    print("Left ToF = Raspberry Pi JSON")
    print("Center/Right ToF = UDP (if available)")
    print("Press Ctrl+C to stop")
  

    while True:

        with state.lock:

            left = state.left_distance
            center = state.center_distance
            right = state.right_distance

            left_risk = state.left_risk
            center_risk = state.center_risk
            right_risk = state.right_risk

            ts = state.tof_timestamp

        
        #TIMESTAMP AGE
        
        age = None

        if ts is not None:
            age = time.time() - ts

        
        #ALL PATHS BLOCKED TRIGGER
        #Semantic mode if all directions dangerous
        
        all_blocked = (
            left_risk is not None
            and center_risk is not None
            and right_risk is not None
            and left_risk >= 0.8
            and center_risk >= 0.8
            and right_risk >= 0.8
        )

        
        #OUTPUT
        
        print(
            f"\nTimestamp age: {age:.3f}s"
            if age is not None
            else "\nNo timestamp yet"
        )

        print(
            f"LEFT   : {left} mm   | Risk: {left_risk}"
        )

        print(
            f"CENTER : {center} mm | Risk: {center_risk}"
        )

        print(
            f"RIGHT  : {right} mm  | Risk: {right_risk}"
        )

        
        # BASIC STATUS
        
        if left is not None and left > 0:
            print("Left ToF JSON pipeline working")
        else:
            print("❌ Left ToF missing")

        if center is not None and center > 0:
            print("center UDP ToF active")
        else:
            print("Center UDP not detected")

        if right is not None and right > 0:
            print("Right UDP ToF active")
        else:
            print("Right UDP not detected")

        
        #SYSTEM MODE
        
        print("\nSYSTEM MODE")

        if all_blocked:
            print("SEMANTIC MODE TRIGGERED")
            print("Reason: All ToF paths blocked")

        else:
            print("NAVIGATION MODE ACTIVE")

        time.sleep(0.5)


if __name__ == "__main__":
    main()