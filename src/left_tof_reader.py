import time
import json
import board
import busio

from adafruit_vl53l1x import VL53L1X

FILE_PATH = "/home/sprojpi/Desktop/raahnuma/shared_data/left_tof.json"

#i2c
i2c = busio.I2C(board.SCL, board.SDA)

sensor = VL53L1X(i2c)

#config
sensor.distance_mode = 2   #lONG mode
sensor.timing_budget = 100  #ms

sensor.start_ranging()

print("Left ToF started")

while True:

    try:

        if sensor.data_ready:

            distance_cm = sensor.distance
            sensor.clear_interrupt()

            if distance_cm is None:
                continue

            # Convert to mm
            distance_mm = distance_cm * 10

            data = {
                "left_tof": distance_mm,
                "timestamp": time.time()
            }

            with open(FILE_PATH, "w") as f:
                json.dump(data, f)

            print("LEFT TOF:", distance_mm, "mm")

    except Exception as e:
        print("Left ToF error:", e)

    time.sleep(0.05)