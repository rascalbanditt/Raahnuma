import numpy as np
from scipy.spatial.transform import Rotation as R

from PyQt6.QtWidgets import QApplication
import pyqtgraph.opengl as gl
import pyqtgraph as pg

from imu_thread import IMUThread
from shared_state import SharedState
from coordinate_transform import relative_orientation


#IMU pipeline 

state = SharedState()
imu = IMUThread(state)
imu.start()


#  Qt Application

app = QApplication([])

view = gl.GLViewWidget()
view.show()
view.setWindowTitle("RAAHNUMA IMU Visualizer")
view.setCameraPosition(distance=3)

grid = gl.GLGridItem()
grid.scale(1,1,1)
view.addItem(grid)




def create_cube(size=0.2, color=(1,0,0,1)):

    vertices = np.array([
        [-1,-1,-1],
        [ 1,-1,-1],
        [ 1, 1,-1],
        [-1, 1,-1],
        [-1,-1, 1],
        [ 1,-1, 1],
        [ 1, 1, 1],
        [-1, 1, 1]
    ], dtype=float)

    faces = np.array([
        [0,1,2], [0,2,3],
        [4,5,6], [4,6,7],
        [0,1,5], [0,5,4],
        [2,3,7], [2,7,6],
        [1,2,6], [1,6,5],
        [0,3,7], [0,7,4]
    ])

    vertices *= size/2

    meshdata = gl.MeshData(vertexes=vertices, faces=faces)

    cube = gl.GLMeshItem(
        meshdata=meshdata,
        drawEdges=True,
        smooth=False,
        color=color,
        edgeColor=(0,0,0,1)
    )

    return cube



body_cube = create_cube(0.4,(0,0,1,0.7))   # blue
head_cube = create_cube(0.3,(1,0,0,0.7))   # red

view.addItem(body_cube)
view.addItem(head_cube)

HEAD_OFFSET = np.array([0,0,0.8])



def update():

    with state.lock:
        head_q = state.head_q
        body_q = state.body_q

    if body_q is None or head_q is None:
        return


    # BODY orientation
    r_body = R.from_quat(body_q)
    rot_body = r_body.as_matrix()

    body_cube.resetTransform()


    axis = r_body.as_rotvec()
    angle = np.linalg.norm(axis)

    if angle > 0:
        axis = axis / angle
        body_cube.rotate(np.degrees(angle), axis[0], axis[1], axis[2])


    body_cube.translate(0,0,0)


    # HEAD orientation relative to body
    q_rel = relative_orientation(body_q, head_q)

    r_head = R.from_quat(q_rel)

    head_cube.resetTransform()


    axis = r_head.as_rotvec()
    angle = np.linalg.norm(axis)

    if angle > 0:
        axis = axis / angle
        head_cube.rotate(np.degrees(angle), axis[0], axis[1], axis[2])


    head_cube.translate(*HEAD_OFFSET)


timer = pg.QtCore.QTimer()
timer.timeout.connect(update)
timer.start(16)   #60 FPS

app.exec()
