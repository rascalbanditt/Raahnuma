# Raahnuma: Edge AI Assistive Navigation Wearable

Senior Year Project (EE499/EE500)
Lahore University of Management Sciences (LUMS)

## Overview

Raahnuma is an edge-AI wearable navigation system designed to assist visually impaired users through real-time environmental perception and audio guidance.

The system combines:

- Real-time object detection using YOLOv8
- Walkable-surface semantic segmentation
- Time-of-Flight obstacle sensing
- Head orientation tracking using BNO080 IMU
- Sensor fusion and decision making
- Context-aware audio feedback
- Distributed ESP32-based sensing architecture

All perception and navigation decisions execute locally on a Raspberry Pi 5 without requiring cloud connectivity.

---

## System Architecture

### Head Module

- ESP32-CAM video streaming
- BNO080 orientation sensing

### Belt Module

- Raspberry Pi 5
- Three VL53L1X ToF sensors
- Power management circuitry
- Audio output subsystem

### Communication

- ESP-NOW (sensor transmission)
- UDP networking
- Raspberry Pi hotspot mode

---

## Features

### Navigation Mode

- Walkable-region segmentation
- Direction guidance
- Obstacle avoidance
- Emergency stop detection

### Object Query Mode

- Semantic scene understanding
- Object identification
- Context-aware announcements

### Sensor Fusion

- Vision-based perception
- ToF obstacle sensing
- IMU-based gaze estimation

---

## Software Components

```text
src/
├── camera_thread.py
├── segmentation.py
├── esp32_yolo.py
├── tof_thread.py
├── imu_thread.py
├── sensor_fusion.py
├── decision_engine.py
├── fsm.py
├── feedback.py
└── main.py
```

---

## Models

| Model | Purpose |
|---------|---------|
| YOLOv8n | Object Detection |
| U-Net | Walkable Surface Segmentation |
| StairNet | Stair Detection |

Model weights are not included in this repository due to size limitations.

---

## Hardware

- Raspberry Pi 5 (8GB)
- ESP32-CAM
- ESP32-C3
- BNO080 IMU
- VL53L1X ToF Sensors (×3)
- Power Banks
- USB Audio Interface

---

## Performance

| Metric | Value |
|----------|----------|
| Object Detection FPS | ~18 FPS |
| Segmentation FPS | ~15 FPS |
| End-to-End Runtime | ~10–12 FPS |
| Average System Latency | ~85 ms |
| Navigation Response | <150 ms |

---

## Installation

```bash
git clone https://github.com/<username>/Raahnuma.git

cd Raahnuma

pip install -r requirements.txt
```

---

## Running

```bash
python src/main.py
```

---

## Authors

- Amina Batool
- Lina Nouman
- Moomal Alvi

Electrical Engineering Department

Lahore University of Management Sciences (LUMS)

2025–2026

---

## License

This repository is provided for academic and educational purposes.
