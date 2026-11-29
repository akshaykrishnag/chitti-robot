# Movement safety

No physical movement was run for this checkpoint. Source inspection does not prove live stopping performance.

The Step 31 ROS driver sends `X4` at startup, repeats `<command>?` every 100 ms, locks after 350 ms without a fresh movement command, and attempts `X` at normal shutdown. The combined Pico source stops after 500 ms without a movement command, on invalid sensor data, or at 30 cm front clearance. The ROS driver starts locked and requires a `Trigger` call on `/chitti/safety/rearm` plus clear, fresh, stopped Pico telemetry. These are source observations; deployed firmware, sensor-failure behavior, rearming, and physical stopping have not been tested here. `bench_motion.py` publishes to `/chitti/bench_cmd_vel`, which the copied motor driver does not subscribe to.

Before any future test, inspect deployed firmware, motor power and common ground, the ultrasonic ECHO divider, sensor health, and the physical power cutoff. Immobilize or lift the robot for first tests. Verify watchdogs, failed-sensor behavior, deliberate rearming, forward motion, braking, and measured stopping distance under supervision. Cloud planner latency must not be relied on for real-time safety; obstacle and command safety must be local.
