# Chitti robotics project

Chitti is a physically tested mobile robot project with a Raspberry Pi 5, Raspberry Pi Pico, USB camera, ROS 2 Jazzy, and laptop based YOLO11n vision. This repository preserves the existing local implementations and a user-transferred copy of the Raspberry Pi ROS source.

## What is here

| Path | Purpose |
| --- | --- |
| `pico/main.py` | MicroPython motor controller and 500 ms serial watchdog |
| `pico/motor_test.py` | Pico LED hardware smoke test; despite its name it does not drive motors |
| `raspberry_pi/controller.py` | Earlier Windows Tkinter WASD serial controller |
| `raspberry_pi/chitti_ws/src/chitti_driver/` | Copied ROS 2 motor driver package, resource, tests and `.save` backup |
| `raspberry_pi/image_rotation.py` | Copied ROS image rotation node |
| `vision/object_detection.py` | YOLO11n inference on `/image_raw` MJPEG stream |
| `vision/object_detection_backup.py` | Earlier inference variant on `/image_corrected` |
| `vision/object_tracking.py` | YOLO11n plus ByteTrack and trails |
| `vision/object_detection_openvino.py` | Preserved OpenVINO experiment; outside current development plan |
| `vision/yolo11n.pt` | Existing model weights |
| `vision/yolo11n_openvino_model/` | Preserved experimental export |
| `test.jpg`, `fisheye_test.jpg` | Existing camera test images |

The initial local audit found no Git repository, dependency manifest, ROS package, camera rotation program, or structured visual perception program. The ROS package and rotation node were subsequently copied from the Pi. No structured visual perception program has been found.

## Laptop setup (Windows)

Use Python 3.10 or newer and VS Code/PowerShell. The existing virtual environment is `vision/.venv`; it is intentionally excluded from Git. From the repository root:

```powershell
py -m venv vision/.venv
vision/.venv/Scripts/python.exe -m pip install --upgrade pip
vision/.venv/Scripts/python.exe -m pip install -r requirements-vision.txt
```

The vision scripts use CPU inference (`DEVICE = "cpu"`), so they do not require NVIDIA hardware. They expect the model and working directory to be `vision`, and an MJPEG stream served locally on port 8081 from a ROS image topic. Run only when the camera stream is available:

```powershell
Set-Location vision
.venv/Scripts/python.exe object_detection.py
# or: .venv/Scripts/python.exe object_tracking.py
```

`object_detection.py` and `object_tracking.py` read `/image_raw`; the backup and OpenVINO experiment read `/image_corrected`. Confirm the web video server forwards the desired Pi topic to `http://127.0.0.1:8081/stream` before running. The current scripts use a hard coded URL; no automatic SSH forwarding is included.

For the older Windows controller, install `requirements-controller.txt`, set its `PORT` (currently `COM10`) to the Pico's actual COM port, and use it only in a cleared, supervised test area. It transmits movement commands. Do not run it as part of repository validation.

## Motor system and safety

The locally verified Pico firmware reads one character at a time from USB serial. `W/S/A/D/X` mean forward/backward/left/right/stop; digits `1` through `9` set PWM to 10 through 90%. It starts at **60%**, not 40%. The watchdog stops both motors if no valid movement or stop command arrives for more than **500 ms**. On direction changes it stops first and waits 50 ms. It starts with all motor outputs off and stops in `finally` on normal exceptions.

Pico to L298N wiring as encoded in `pico/main.py`: GP2→ENA, GP3→IN1, GP4→IN2, GP5→IN3, GP6→IN4, GP7→ENB. PWM frequency is 1 kHz. Power supply, ground, motor terminals, wheel polarity, and any level shifting must be verified on the physical robot; they are not established by source alone. Use a common ground and a motor supply appropriate for the motor/driver; do not power motors from Pico GPIO. Disconnect motor power or lift the wheels before changing firmware or testing serial control. Keep an accessible physical power cutoff.

The copied Pi ROS bridge subscribes to `/cmd_vel` (`geometry_msgs/msg/Twist`). It prioritizes angular commands over linear commands, maps them to `A/D/W/S`, and sends the current letter every 100 ms. When no fresh ROS command arrives for more than **350 ms**, it sends `X`. On startup it opens `/dev/ttyACM0` at 115200 baud and sends `X4`, stopping the Pico and setting PWM to **40%**. It sends `X` on normal shutdown. These are source-level observations, not a live hardware test. The Pico firmware defaults to 60% until the bridge sends `4`.

## Pi source backup and portability

Pi target: Ubuntu 24.04 ARM64, ROS 2 Jazzy, user `chitti`, workspace `/home/chitti/chitti_ws`. The copied package includes `motor_driver.py`, `setup.py`, `setup.cfg`, `package.xml`, resource and tests. See [docs/pi-retrieval.md](docs/pi-retrieval.md) for read-only transfer and remaining verification commands. Keep ROS generated `build`, `install`, and `log` out of Git. The Pico firmware deployed on hardware remains unverified.

## Cameras

The following settings are historical user reports, not verified by local code or a current device probe:

| Camera | USB ID | Reported working mode | ROS pixel format | Rotation |
| --- | --- | --- | --- | --- |
| OpenAICam monochrome | `32e6:9251` | 640×480 at 60 FPS | `mjpeg2rgb` | Previously 90° software rotation |
| ARC International HD USB fisheye | `05a3:9420` | 640×480 at 30 FPS | `yuyv` | Check mounting |
| Third USB camera, model unknown | Unknown | 640×480 at 30 FPS recommended | `yuyv` | Initially disabled |

The fisheye camera's 1280×720 MJPEG mode reportedly caused a segmentation fault. Verify device path, supported modes, model and sustained FPS on the Pi before editing launch configuration. The three cameras are interchangeable, not concurrent requirements.

The copied `image_rotation.py` subscribes to `/image_raw`, publishes `/image_corrected`, and has a `rotation` parameter restricted to 0, 90, 180, or 270 degrees; its default is 90 degrees. It preserves the input timestamp and sets frame ID `camera_upright_optical_frame`. The node is stored outside a ROS package in the copied source.

## Scope and next work

This snapshot retains the OpenVINO experiment as history. Current goals are camera based YOLO11n detection, ByteTrack and structured perception. VLM integration, IMU integration and autonomous movement are future work. LiDAR SLAM, Nav2, CUDA and OpenVINO are outside the current implementation plan.
