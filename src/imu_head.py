import socket
import numpy as np
from scipy.spatial.transform import Rotation as R


class HeadIMU:

    def __init__(self):

        UDP_PORT = 5006

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", UDP_PORT))
        self.sock.settimeout(0.1)

        print("Head IMU (BNO08x) listening on", UDP_PORT)

        # Last valid orientation
        self.yaw = 0.0
        self.pitch = 0.0
        self.roll = 0.0

    def read_orientation(self):

        try:
            data, addr = self.sock.recvfrom(1024)

            msg = data.decode().strip()

            parts = msg.split(",")

            if len(parts) != 3:
                return self.get_quaternion()

            yaw, pitch, roll = map(float, parts)

            self.yaw = yaw
            self.pitch = pitch
            self.roll = roll

        except:
            #if timeout/corrupt packet then retain previous orientation
            pass

        return self.get_quaternion()

    def get_quaternion(self):
        """
        Convert Yaw-Pitch-Roll (degrees) → quaternion
        Returns [x, y, z, w]
        """

        #Degrees to radians
        y = np.radians(self.yaw)
        p = np.radians(self.pitch)
        r = np.radians(self.roll)

        #ZYX convention:
        #yaw to Z# src/imu_head.py

import socket
import time
import numpy as np
from scipy.spatial.transform import Rotation as R


class HeadIMU:

    def __init__(self):

        UDP_PORT = 5006

        self.sock = socket.socket(
            socket.AF_INET,
            socket.SOCK_DGRAM
        )

        self.sock.bind(("0.0.0.0", UDP_PORT))
        self.sock.settimeout(0.1)

        print("Head IMU (BNO08x) listening on", UDP_PORT)

        #LAST VALID
        self.yaw = 0.0
        self.pitch = 0.0
        self.roll = 0.0

        self.esp_timestamp = 0
        self.pi_timestamp = time.time()

    def read_orientation(self):

        try:

            data, addr = self.sock.recvfrom(1024)

            self.pi_timestamp = time.time()

            msg = data.decode().strip()

            parts = msg.split(",")

            # Expected:
            # timestamp,yaw,pitch,roll
            if len(parts) != 4:
                return self.get_data()

            self.esp_timestamp = int(parts[0])

            self.yaw = float(parts[1])
            self.pitch = float(parts[2])
            self.roll = float(parts[3])

        except:
            pass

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
            "pi_timestamp": self.pi_timestamp
        }
        # pitch → Y
        # roll → X
        rot = R.from_euler('zyx', [y, p, r], degrees=False)

        quat = rot.as_quat()   # [x, y, z, w]

        return quat