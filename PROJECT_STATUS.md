# Step 31 — Pre-Autonomy Integration

**Status labels:** source-verified means inspected in this repository; reported means supplied by the project owner but not yet checked against the latest Pi source; pending means no test pass is claimed.

## Source-verified in the prior checkpoint

- ROS 2 `chitti_driver` subscribes to `/cmd_vel` as `geometry_msgs/msg/Twist`, sends one-character serial commands on `/dev/ttyACM0` at 115200 baud, initializes with `X4` (stop, 40% PWM), and uses a 350 ms command timeout.
- Earlier Pico `main.py` drives GP2–GP7, defaults to 60% PWM until changed, and stops after a 500 ms serial watchdog timeout.
- Camera rotation reads `/image_raw`, publishes `/image_corrected`, and defaults to 90 degrees clockwise.
- Older laptop vision scripts use CPU YOLO11n and ByteTrack on an MJPEG stream. They are distinct from Pi Hailo scripts.

## Source-verified in the Step 31 transfer

- Hailo detection, ByteTrack, structured scene export, and ROS perception bridge scripts exist. Runtime accuracy was not retested.
- Gemini VLM, conversational, voice, and smart assistant scripts exist. `task_planner.py` validates proposed actions locally and stays in dry-run mode.
- Combined Pico source reads GP8/GP9 ultrasonic data, enforces a 30 cm stop threshold, caps PWM at 40%, and returns `DIST` telemetry. The current ROS driver parses it, publishes distance/safety, and exposes a rearm service. Deployed firmware and live safety remain unverified.
- `task_executor.py` computes track/alignment decisions in dry-run mode without motor publishing.
- `bench_motion.py` publishes a bounded 0.5 s forward `Twist` to `/chitti/bench_cmd_vel`. The copied motor driver subscribes to `/cmd_vel`, so no bench-topic bridge is present. No physical bench test is claimed.

## Reported demonstrations not independently retested

Physical motor operation; live browser video; Gemini responses and Bluetooth/Piper audio; ultrasonic measurement and safety under real hardware conditions. Nine English and Roman Hindi instructions were reportedly classified, with cloud planning times of 1.06–5.33 seconds. The source contains these paths, but this checkpoint did not rerun the demonstrations.

## Pending / not passed

Communication watchdog, sensor-failure protection, and dedicated rearming **live verification**; forward and vision-guided bench motion; physical stopping/braking tests; automatic alignment, object approach, person following, unified assistant, standalone startup, and end-to-end autonomous physical movement. Deployed Pico firmware has not been compared. Steps 31.3–31.5 have source for dry-run execution, a dedicated rearm service, and an isolated bench publisher, but no deferred physical test is established as passed. The exact numbered step mapping was not supplied.

## Limitations

YOLO accuracy and track continuity need improvement; IDs can change after occlusion. One front ultrasonic sensor measures front clearance, not distance to a selected visual target. SQLite long-term memory and IMU are postponed. No LiDAR, Nav2, SLAM, encoders, or calibrated odometry are available.
