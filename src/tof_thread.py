# src/tof_thread.py

import threading
import socket
import time
import json

UDP_PORT = 12345
LEFT_FILE = "/home/sprojpi/Desktop/raahnuma/shared_data/left_tof.json"


class ToFThread(threading.Thread):

    def __init__(self, state):
        super().__init__()
        self.state = state
        self.daemon = True

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", UDP_PORT))
        self.sock.settimeout(0.1)

        self.center = -1
        self.right = -1
        self.left = -1

    #risk scoring
    def center_risk_score(self, mm):
        """
        Center ToF should be less aggressive.
        800–1200 mm should mean caution, not blocked.
        """

        if mm is None or mm <= 0:
            return 0.0

        if mm <= 500:
            return 1.0 #very close: emergency

        elif mm <= 800:
            return 0.85#high risk

        elif mm <= 1200:
            return 0.45 #caution only, still allow forward if segmentation is walkable

        else:
            return 0.10 #mostly safe


    def side_risk_score(self, mm):
        """
        Left/right ToF can be more sensitive because they indicate side blockage.
        """

        if mm is None or mm <= 0:
            return 0.0

        if mm <= 300:
            return 1.0  #side very close / blocked

        elif mm <= 600:
            return 0.85  #side high risk

        elif mm <= 1000:
            return 0.45 #side caution

        else:
            return 0.10 #mostly safe

    #LEFT FROM JSON-
    def read_left_json(self):

        try:
            with open(LEFT_FILE, "r") as f:
                data = json.load(f)

            age = time.time() - data["timestamp"]

            if age < 0.3:
                return data["left_tof"]

        except Exception as e:
            print("Left JSON read error:", e)

        return self.left

    def run(self):

        print("ToF Thread Started...")

        while True:

            now = time.time()

            #LEFT from tof_env
            self.left = self.read_left_json()

            #UDP (center + right)
            try:

                data, _ = self.sock.recvfrom(1024)
                msg = data.decode().strip()

                parts = msg.split(",")

                if len(parts) == 3:

                    _, c, r = parts

                    c = int(c)
                    r = int(r)

                    if c > 0:
                        self.center = c
                    if r > 0:
                        self.right = r

            except socket.timeout:
                pass

            #RISK
            left_risk = self.side_risk_score(self.left)
            center_risk = self.center_risk_score(self.center)
            right_risk = self.side_risk_score(self.right)

            #SHARED STATE
            with self.state.lock:

                self.state.left_distance = self.left
                self.state.center_distance = self.center
                self.state.right_distance = self.right

                self.state.left_risk = left_risk
                self.state.center_risk = center_risk
                self.state.right_risk = right_risk

                self.state.tof_timestamp = now

            print(
                f"L:{self.left} C:{self.center} R:{self.right}"
            )

            time.sleep(0.05)