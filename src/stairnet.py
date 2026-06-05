# src/stairnet.py

import cv2
import numpy as np
import onnxruntime as ort

#stairnet was used in testing however the final implementation doesn't include it due to the excessive cpu load for pi
#However future improvement such as having a hailo accelerator can allow yolov8n to have an additional stair class as well and a 
#depth camera would be more helpful 

class StairNet:

    def __init__(self):

        self.session = ort.InferenceSession(
            "../models/stairnet.onnx",
            providers=["CPUExecutionProvider"]
        )

        self.input_name = self.session.get_inputs()[0].name
        self.input_size = 96  

    def preprocess(self, frame):

        img = cv2.resize(frame, (self.input_size, self.input_size))
        img = img.astype(np.float32) / 255.0


        img = img.transpose(2, 0, 1)
        img = np.expand_dims(img, axis=0)

        return img

    def infer(self, frame):

        img = self.preprocess(frame)

        outputs = self.session.run(None, {self.input_name: img})[0]

        prob = float(outputs.squeeze())  

        if prob > 0.5:
            cls = 1  
        else:
            cls = 0   

        return {
            "class": cls,
            "confidence": prob
        }