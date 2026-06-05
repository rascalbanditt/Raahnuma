from imu_body import BodyIMU

imu = BodyIMU()

while True:
    print(imu.read_orientation())