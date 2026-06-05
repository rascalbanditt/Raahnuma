# segmentation.py

import cv2
import numpy as np
import onnxruntime as ort


class WalkableSegmentationONNX:

    def __init__(self):
    
        model_path = "../models/model.onnx"

        self.session = ort.InferenceSession(
            model_path,
            providers=["CPUExecutionProvider"]
        )

        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name

        self.img_size = 320
        self.threshold = 0.65   # stricter threshold to reduce wall false positives

    def preprocess(self, frame):
        original_h, original_w = frame.shape[:2]

        img = cv2.resize(frame, (self.img_size, self.img_size))
        img = img.astype(np.float32) / 255.0

        #HWC to CHW
        img = np.transpose(img, (2, 0, 1))

        #Add batch dimension
        img = np.expand_dims(img, axis=0)

        return img, original_h, original_w

    def infer(self, frame):

        if frame is None:
            return None

        input_tensor, original_h, original_w = self.preprocess(frame)

        #ONNX inference
        pred = self.session.run(
            [self.output_name],
            {self.input_name: input_tensor}
        )[0]

        #Output shape: (1,1,H,W)
        mask = pred[0, 0]

        #threshold
        binary_mask = (mask > self.threshold).astype(np.uint8)

        #Resize back to original frame
        binary_mask = cv2.resize(
            binary_mask,
            (original_w, original_h),
            interpolation=cv2.INTER_NEAREST
        )

        return binary_mask