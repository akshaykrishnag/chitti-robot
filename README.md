# Chitti robotics project — Step 31 checkpoint

Chitti is a four-wheel mobile robot built around a Raspberry Pi 5, Pico, USB camera, ROS 2 Jazzy, and a Hailo AI accelerator. This repository is a **source checkpoint**, not a verified autonomous driving release. It preserves working paths and older experiments; no software was deployed to the robot for this checkpoint.

**New reader:** Start with [PROJECT_STATUS.md](PROJECT_STATUS.md) for what exists and what still needs testing. Then read [INSTALL.md](INSTALL.md), [HARDWARE.md](HARDWARE.md), [SAFETY.md](SAFETY.md), and [docs/ROS_INTERFACES.md](docs/ROS_INTERFACES.md). Clone with `git clone https://github.com/akshaykrishnag/chitti-robot.git` after access is granted. A ZIP extraction contains the source but no Git history.

The repository is intended to be private, but GitHub currently exposes the earlier snapshot publicly. This checkpoint will not be pushed until visibility is corrected and verified.

## Source map

| Path | Purpose |
| --- | --- |
| `raspberry_pi/checkpoint_step31/chitti_driver/` | Current copied ROS motor/sensor package, resource, tests, and prior driver backups |
| `raspberry_pi/checkpoint_step31/hailo/` | Hailo YOLO11n detection, ByteTrack, perception export, ROS bridge |
| `raspberry_pi/checkpoint_step31/assistant/` | Gemini VLM, conversation, voice, and smart assistant |
| `raspberry_pi/checkpoint_step31/sensors/` | Ultrasonic test and Pico motor/sensor firmware source |
| `raspberry_pi/checkpoint_step31/autonomy/` | Task planner, dry-run executor, bench publisher |
| `raspberry_pi/chitti_ws/src/chitti_driver/` | Earlier ROS motor-only package backup |
| `raspberry_pi/image_rotation.py` | Earlier ROS camera rotation node |
| `pico/` | Earlier MicroPython motor firmware and LED test |
| `vision/` | Older Windows/laptop CPU YOLO and tracking experiments |
| `scripts/` | Read-only Pi source transfer script |
| `docs/` | ROS interfaces and Pi retrieval notes |

The Step 31 copy is organized as a snapshot rather than moved into a new deployment layout, so a reader can see exactly which Pi directory each file came from. [INSTALL.md](INSTALL.md) maps the snapshot to Pi paths and gives commands for each subsystem. The deployed Pico firmware and optional `/home/chitti/Robot/raspberry_pi/` folder have not been verified.

## System architecture

The diagram shows the **intended integrated flow**. [PROJECT_STATUS.md](PROJECT_STATUS.md) distinguishes source-backed components from reported demonstrations and pending physical tests.

```mermaid
flowchart LR
  Camera[USB camera] --> Hailo[Hailo YOLO11n] --> ByteTrack --> Perception[Structured perception] --> ROSBridge[ROS 2 perception bridge]
  Camera --> VLM[Gemini visual reasoning]
  User[User instruction] --> Planner[Gemini task planner] --> Validator[Local validator] --> Executor[Task executor] --> Safety[Movement safety controller] --> Driver[ROS 2 motor driver] --> Pico[Pico RP2040] --> L298N --> Motors
  HC[HC-SR04] --> Pico --> Telemetry[ROS 2 distance and safety topics] --> Safety
  VLM --> Planner
  Planner --> TTS[Piper or eSpeak NG] --> Bluetooth[Bluetooth audio]
```

The Pi environment is Ubuntu 24.04 ARM64 and ROS 2 Jazzy. The reported hardware is Raspberry Pi 5 (8 GB) plus Raspberry Pi AI HAT+ with Hailo-8 (26 TOPS). Source uses a YOLO11n HEF, HailoRT, OpenCV, ByteTrack via `supervision`, Gemini 3.1 Flash-Lite, Piper/eSpeak NG, MicroPython and PySerial. HailoRT 4.23.0 is the reported installed version and was not queried on the Pi during this source transfer. The older Windows scripts use CPU YOLO11n; their OpenVINO export is historical.

## Current boundaries

Step 31 is **Pre-Autonomy Integration**. The executor makes dry-run decisions and does not publish motor commands. A separate bench script publishes bounded forward commands to `/chitti/bench_cmd_vel`; the copied motor driver listens to `/cmd_vel`, so no bench-topic bridge is present in this snapshot. Physical autonomous movement, watchdog/sensor/rearm verification, and braking tests remain pending. The front ultrasonic reading measures front clearance, not the distance to a selected visual object. No LiDAR, Nav2, SLAM, wheel encoders, or calibrated odometry are used. IMU and SQLite long-term memory are postponed. Step 32 plans automatic alignment, bounded approach, person following, and a unified assistant.

## Models and credentials

New checkpoints omit Hailo HEF, Piper ONNX, PyTorch/OpenVINO binaries, camera test images, runtime JSON/image/audio, virtual environments, and ROS build output. The original Git commit included old model binaries and two test images; this checkpoint removes them from the tracked tip **without rewriting history**. See [INSTALL.md](INSTALL.md) for model paths and setup. Keep `GEMINI_API_KEY` in the local environment, never in the repository.
