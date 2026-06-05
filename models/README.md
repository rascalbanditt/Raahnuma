# Models

This folder contains information about the machine learning models used in Raahnuma.

The trained weights are not included in the repository because of file size limitations and to keep the repository lightweight.

## Models Used

### YOLOv8n

Used for real-time object detection.

Training data consisted of:

* COCO dataset classes
* Custom LUMS campus classes

  * Wing Door
  * SSE Lift
  * Wing Scanner

The final system runs two object detection models simultaneously:

1. General-purpose COCO detection
2. Campus-specific landmark detection

---

### U-Net

Used for walkable-region segmentation and navigation guidance.

Training data included:

* Indoor corridors
* Staircases
* Low-light environments
* Obstacle-rich scenes
* Custom ESP32-CAM footage collected on campus

The final deployed segmentation model was converted to ONNX and executed using ONNX Runtime on the Raspberry Pi 5.

---

### Fast-SCNN

Evaluated during development as a lightweight segmentation architecture.

Although computationally efficient, it produced less reliable free-space masks than U-Net and was not selected for final deployment.

---

### YOLOv8 Instance Segmentation

Evaluated for multi-class scene segmentation using a custom dataset.

The model generated detailed object masks but required significantly more computation than was available for stable real-time deployment on the Raspberry Pi 5.

---

### StairNet

Experimental staircase detection model used during development.

Evaluated as a supplementary perception module but not integrated into the final runtime pipeline.

---

## Model Files

The following files are intentionally excluded from this repository:

* `best.pt`
* `walkable_seg_best.pt`
* `walkable_seg_best.onnx`
* `stairnet.onnx`

Model weights can be regenerated using the training scripts and datasets described in the project report.

## Final Deployed Models

| Model                  | Purpose                      |
| ---------------------- | ---------------------------- |
| YOLOv8n                | Object Detection             |
| U-Net (ONNX)           | Walkable Region Segmentation |
| BNO080 + Sensor Fusion | Orientation Tracking         |
| VL53L1X Array          | Obstacle Sensing             |

## Notes

The goal of Raahnuma was not to achieve the highest possible benchmark accuracy, but to develop a complete edge-AI wearable navigation system capable of operating in real time on embedded hardware.
