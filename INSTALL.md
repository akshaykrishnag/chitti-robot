# Installation and restart guide

Run commands under the stated operating system. This guide does not run motor tests; read [SAFETY.md](SAFETY.md) before launching motor-capable programs.

## Windows PowerShell: clone and old laptop vision

```powershell
git clone https://github.com/akshaykrishnag/chitti-robot.git
cd chitti-robot
py -m venv vision/.venv
vision/.venv/Scripts/python.exe -m pip install -r requirements-vision.txt
```

Older `vision/` scripts expect `yolo11n.pt` in the working directory and a local MJPEG stream on port 8081. If the weight is absent, run `cd vision` then `.venv/Scripts/python.exe -c "from ultralytics import YOLO; YOLO('yolo11n.pt')"`; Ultralytics downloads its standard weight. See the [official YOLO11 model guide](https://docs.ultralytics.com/models/yolo11/). The original OpenVINO export is historical. Do not launch `raspberry_pi/controller.py` for setup; it sends motor commands and requires a verified COM port and `requirements-controller.txt`.

## Raspberry Pi SSH shell: earlier ROS and camera source

Install ROS 2 Jazzy and dependencies declared in `chitti_driver/package.xml`, plus Ubuntu `python3-serial`. On the Pi:

```bash
source /opt/ros/jazzy/setup.bash
cd ~/chitti_ws
colcon build --packages-select chitti_driver
source install/setup.bash
```

The Step 31 motor node restart command is `ros2 run chitti_driver motor_driver` after building the reviewed Step 31 package. **It is motor-capable; only run in a supervised safe test.** It opens `/dev/ttyACM0`. The earlier camera node can be restarted with `python3 ~/chitti_camera/image_rotation.py` after sourcing ROS and installing OpenCV/CvBridge. It converts `/image_raw` to `/image_corrected`.

## Raspberry Pi SSH shell: Step 31 applications

The copied scripts use these paths on the Pi. First source ROS 2 with `source /opt/ros/jazzy/setup.bash`; leave existing Pi environments and deployed files as they are. Restart each subsystem from its own directory so sibling imports resolve:

```bash
cd ~/chitti_hailo
python3 hailo_perception.py
```

In a second SSH shell, with ROS sourced:

```bash
cd ~/chitti_hailo
python3 perception_bridge.py
```

`hailo_perception.py` uses `/dev/video0`, `models/yolov11n.hef`, writes scene and image-bearing observation JSON in `/dev/shm`, and serves the Hailo browser stream on Pi localhost port 8082. The bridge publishes `/chitti/detections`. Actual camera device, HEF compatibility, and browser access depend on the Pi configuration. These commands start vision only, not motors.

For the text/vision/voice assistant, from another Pi shell:

```bash
cd ~/chitti_vlm
python3 chitti_smart_assistant.py
```

It needs `GEMINI_API_KEY` in the environment, `google-genai`, eSpeak NG or local Piper voices under `~/chitti_tts/voices`, and a configured Bluetooth/PipeWire output. It can send a camera snapshot to Gemini. `python3 ~/chitti_autonomy/task_planner.py --self-test` exercises the local validator without a cloud call or motor command. The plain planner and `task_executor.py` are dry-run programs. **Do not run `bench_motion.py` as a setup check:** it publishes a forward velocity on `/chitti/bench_cmd_vel` and could become motor-capable if remapped or bridged.

Keep Hailo `.hef` files and Piper `.onnx` voice files outside Git. The source expects `~/chitti_hailo/models/yolov11n.hef`; first back up the known working Pi HEF externally, or obtain a Hailo-8/installed HailoRT-compatible YOLO11n HEF from the [official Hailo Model Zoo](https://github.com/hailo-ai/hailo_model_zoo). Hailo's [compatibility mapping](https://github.com/hailo-ai/hailo-apps/blob/main/hailo_apps/config/config.yaml) maps HailoRT 4.23.x on Hailo-8 to Model Zoo v2.18.0; verify the actual installed version before downloading. Get the selected `.onnx` and matching `.onnx.json` voice files from the [Piper voice repository](https://huggingface.co/rhasspy/piper-voices), then place them under `~/chitti_tts/voices` with names matching `chitti_smart_assistant.py`. The Step 31 source imports `hailo_platform` (HailoRT), OpenCV, NumPy, `supervision`, `rclpy`, ROS message packages, PySerial, and `google-genai`; [requirements-pi-apps.txt](requirements-pi-apps.txt) lists ordinary Python packages. Install HailoRT and ROS through their supported Pi distributions. Store `GEMINI_API_KEY` in the environment or an ignored local `.env` file; never commit keys or generated images/audio.
