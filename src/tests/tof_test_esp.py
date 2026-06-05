import socket
import time

class ToFSensors:

    def __init__(self):

        UDP_PORT = 12345

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("0.0.0.0", UDP_PORT))
        self.sock.settimeout(0.1)

        print("ToF sensors listening on", UDP_PORT)

        self.last_data = (-1, -1)  # (tof1, tof2)

    def read_distances(self):

        try:
            data, addr = self.sock.recvfrom(1024)
        except socket.timeout:
            return self.last_data

        try:
            msg = data.decode().strip()
            d1, d2 = map(int, msg.split(","))
            self.last_data = (d1, d2)
        except:
            return self.last_data

        return self.last_data

if __name__ == "__main__":
    tof = ToFSensors()

    while True:
        d1, d2 = tof.read_distances()
        print(f"ToFCenter: {d1} mm | ToFRight: {d2} mm")
        time.sleep(0.05)