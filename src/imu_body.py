# src/imu_body.py

import socket
import time
import numpy as np
from scipy.spatial.transform import Rotation as R


class BodyIMU:

    def __init__(self):

        UDP_PORT = 5005

        self.sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        )

        self.sock.bind(("0.0.0.0", UDP_PORT))
        self.sock.settimeout(0.1)

        print("Body IMU (BNO08x) listening on", UDP_PORT)

        #LAST VALID
        self.yaw = 0.0
        self.pitch = 0.0
        self.roll = 0.0

        self.esp_timestamp = 0
        self.pi_timestamp = None

        self.packet_count = 0

    def read_orientation(self):

        try:

            data, addr = self.sock.recvfrom(1024)

            self.pi_timestamp = time.time()

            msg = data.decode().strip()

            #debugging
            print("BODY RAW:", msg)

            parts = msg.split(",")

            #Expected:timestamp,yaw,pitch,roll
            if len(parts) != 4:
                print("Invalid BODY packet:", msg)
                return self.get_data()

            self.esp_timestamp = int(parts[0])

            self.yaw = float(parts[1])
            self.pitch = float(parts[2])
            self.roll = float(parts[3])

            self.packet_count += 1

        except socket.timeout:
            pass

        except Exception as e:
            print("Body IMU parse error:", e)

        return self.get_data()

    def get_quaternion(self):

        y = np.radians(self.yaw)
        p = np.radians(self.pitch)
        r = np.radians(self.roll)

        rot = R.from_euler(
            'zyx',
            [y, p, r],
            degrees=False
        )

        return rot.as_quat()

    def get_data(self):

        return {
            "quaternion": self.get_quaternion(),
            "yaw": self.yaw,
            "pitch": self.pitch,
            "roll": self.roll,
            "esp_timestamp": self.esp_timestamp,
            "pi_timestamp": self.pi_timestamp,
            "packet_count": self.packet_count
        }