from imu_thread import IMUThread
from shared_state import SharedState
import time

state = SharedState()

imu_thread = IMUThread(state)
imu_thread.start()

while True:
    with state.lock:
        print("HEAD:", state.head_q)
        print("BODY:", state.body_q)

    time.sleep(0.1)