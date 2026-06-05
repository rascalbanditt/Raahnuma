import numpy as np
import matplotlib.pyplot as plt
from scipy.spatial.transform import Rotation as R
from imu_thread import IMUThread
from shared_state import SharedState
import time


# RAAHNUMA DUAL IMU CALIBRATED VISUALIZER
# - Defines true forward direction
# - Separates head/body frames
# - Uses neutral standing pose as world reference


state = SharedState()

imu = IMUThread(state)
imu.start()

fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')



# HELPER FUNCTIONS


def draw_axes(ax, origin, rot, scale=0.25):

    x = rot[:, 0]
    y = rot[:, 1]
    z = rot[:, 2]

    ox, oy, oz = origin

    ax.quiver(ox, oy, oz, x[0], x[1], x[2], color='r', length=scale)
    ax.quiver(ox, oy, oz, y[0], y[1], y[2], color='g', length=scale)
    ax.quiver(ox, oy, oz, z[0], z[1], z[2], color='b', length=scale)


def draw_cube(ax, center, size, rot, color='k'):

    s = size / 2

    vertices = np.array([
        [-s,-s,-s],
        [ s,-s,-s],
        [ s, s,-s],
        [-s, s,-s],
        [-s,-s, s],
        [ s,-s, s],
        [ s, s, s],
        [-s, s, s]
    ])

    vertices = vertices @ rot.T
    vertices += np.array(center)

    edges = [
        (0,1),(1,2),(2,3),(3,0),
        (4,5),(5,6),(6,7),(7,4),
        (0,4),(1,5),(2,6),(3,7)
    ]

    for e in edges:
        ax.plot(
            [vertices[e[0],0], vertices[e[1],0]],
            [vertices[e[0],1], vertices[e[1],1]],
            [vertices[e[0],2], vertices[e[1],2]],
            color=color
        )



# PHYSICAL BODY MODEL


BODY_ORIGIN = np.array([0, 0, 0])

# Estimated real head placement relative to waist:
HEAD_OFFSET = np.array([0, 0.15, 0.55])


# CALIBRATION


head_reference = None
body_reference = None

#Optional mounting correction
camera_mount_offset = R.from_euler('xyz', [0, 0, 0], degrees=True)


print("CALIBRATION MODE")
print("Wear full system.")
print("Stand upright.")
print("Face forward.")
print("Look straight ahead.")
print("Hold still for 5 seconds...")


time.sleep(5)

while head_reference is None or body_reference is None:

    with state.lock:

        if state.head_q is not None and head_reference is None:
            head_reference = R.from_quat(state.head_q)

        if state.body_q is not None and body_reference is None:
            body_reference = R.from_quat(state.body_q)

print("Calibration complete.")
print("Forward direction established.")



# VISUALIZATION LOOP


while True:

    ax.cla()

    with state.lock:
        head_q = state.head_q
        body_q = state.body_q

    #body imu
    if body_q is not None:

        body_current = R.from_quat(body_q)

        #Relative to calibration pose
        body_relative = body_reference.inv() * body_current

        rot_body = body_relative.as_matrix()

        draw_cube(ax, BODY_ORIGIN, 0.25, rot_body, color='blue')
        draw_axes(ax, BODY_ORIGIN, rot_body)

        #Body forward vector
        body_forward = rot_body[:, 1]

        ax.quiver(
            BODY_ORIGIN[0], BODY_ORIGIN[1], BODY_ORIGIN[2],
            body_forward[0], body_forward[1], body_forward[2],
            length=0.4
        )

    #head imu
    
#HEAD IMU CORRECTION

    if head_q is not None:

        head_current = R.from_quat(head_q)

        #Neutral pose correction
        head_relative = head_reference.inv() * head_current

        #displays left instead of right based on real time testing
        yaw_flip = R.from_euler('z', 180, degrees=True)

        head_relative = yaw_flip * head_relative

        #Camera mount correction
        head_relative = head_relative * camera_mount_offset

        rot_head = head_relative.as_matrix()

        draw_cube(ax, HEAD_OFFSET, 0.20, rot_head, color='red')
        draw_axes(ax, HEAD_OFFSET, rot_head)

        #Head/camera forward vector
        head_forward = rot_head[:, 1]

        ax.quiver(
            HEAD_OFFSET[0], HEAD_OFFSET[1], HEAD_OFFSET[2],
            head_forward[0], head_forward[1], head_forward[2],
            length=0.4
        )

    #connecting head to the body wrt coord tx
    ax.plot(
        [BODY_ORIGIN[0], HEAD_OFFSET[0]],
        [BODY_ORIGIN[1], HEAD_OFFSET[1]],
        [BODY_ORIGIN[2], HEAD_OFFSET[2]],
        linestyle='dashed'
    )


    #RELATIVE HEAD-BODY YAW DEBUG
    if head_q is not None and body_q is not None:

        body_current = R.from_quat(body_q)
        head_current = R.from_quat(head_q)

        relative_rotation = body_current.inv() * head_current

        yaw, pitch, roll = relative_rotation.as_euler('zyx', degrees=True)

        print(
            f"Head relative to body | "
            f"Yaw: {yaw:6.2f}° | "
            f"Pitch: {pitch:6.2f}° | "
            f"Roll: {roll:6.2f}°"
        )

    #axis setting
 
    ax.set_xlim([-1, 1])
    ax.set_ylim([-1, 1])
    ax.set_zlim([-0.2, 1.2])

    ax.set_xlabel("X (Left / Right)")
    ax.set_ylabel("Y (Forward / Backward)")
    ax.set_zlabel("Z (Height)")

    ax.set_title("RAAHNUMA Calibrated Dual IMU System")

    plt.pause(0.01)