# ROS 2 and serial interfaces

| Interface | Message / contract | Status |
| --- | --- | --- |
| `/cmd_vel` | `geometry_msgs/msg/Twist`; earlier driver reads `linear.x`, `angular.z`, threshold ±0.01; standard units m/s and rad/s, but earlier driver uses direction only | Source verified |
| `/image_raw` | `sensor_msgs/msg/Image` | Source verified rotation input |
| `/image_corrected` | `sensor_msgs/msg/Image`, original timestamp, `camera_upright_optical_frame` | Source verified rotation output |
| `/chitti/detections` | `std_msgs/msg/String` containing scene JSON; normalized `center_x`/`center_y`, pixel `bbox` | Source verified |
| `/chitti/distance/front` | `std_msgs/msg/Float32`, metres; NaN when invalid | Source verified |
| `/chitti/safety/status` | `std_msgs/msg/String` containing safety JSON | Source verified |
| `/chitti/bench_cmd_vel` | `geometry_msgs/msg/Twist` published by `bench_motion.py`; no subscriber found in copied motor driver | Source verified, isolated |
| `/chitti/safety/rearm` | `std_srvs/srv/Trigger`; success means request accepted, then check status for actual unlock | Source verified |

Current serial protocol on `/dev/ttyACM0` at 115200 baud: `W` forward, `S` backward, `A` left, `D` right, `X` stop; digits `1`–`9` request PWM, capped at 40% by current Pico source. The ROS driver sends `X4` at startup, then `<command>?` at nominal 10 Hz. `?` requests `DIST,<centimetres-or-INVALID>,<armed:0-or-1>,<requested:W/A/S/D/X>,<actual:W/A/S/D/X>,<applied-pwm:0-to-40>`. Example: `DIST,75.50,1,X,X,0` is clear, armed and stopped. The driver rejects malformed or inconsistent telemetry and publishes NaN distance on invalid data.

The scene bridge reads `/dev/shm/chitti_scene.json`, rejects data older than one second, and publishes unique snapshots. Example message payload (illustrative values): `{"robot":"Chitti","model":"YOLO11n","accelerator":"Hailo-8","processed_at_ns":0,"monotonic_ns":0,"image_width":640,"image_height":480,"object_count":1,"objects":[{"track_id":7,"class_id":39,"object":"bottle","confidence":0.8,"bbox":[10,20,80,180],"center_x":0.07,"center_y":0.21,"position":"left"}]}`. The safety JSON includes `distance_cm`, `sensor_valid`, `pico_armed`, `host_locked`, `movement_allowed`, `lock_reason`, `requested_direction`, `actual_direction`, and `applied_pwm`.

Reported ROS keyboard controls are `i` forward, comma backward, `j` left, `l` right, and `k` stop. No keyboard teleop configuration was copied, so its launch command and mapping remain unverified. Matching `/cmd_vel` input translates to `W/S/A/D/X`, respectively, through the current driver; angular commands take precedence over linear commands.
