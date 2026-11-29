# Hardware and wiring

Reported build: Raspberry Pi 5 (8 GB), Raspberry Pi AI HAT+ with Hailo-8 (26 TOPS), Raspberry Pi Pico RP2040 with MicroPython, L298N, four-wheel differential/skid-drive chassis, USB camera, head-mounted HC-SR04, Bluetooth audio, separate motor power, and common ground. Motor GPIO assignments are confirmed by the earlier firmware; physical pin and sensor assignments are user supplied pending current firmware/hardware inspection.

| Component | GPIO | Pico physical pin |
| --- | --- | ---: |
| L298N ENA | GP2 | 4 |
| L298N IN1 | GP3 | 5 |
| L298N IN2 | GP4 | 6 |
| L298N IN3 | GP5 | 7 |
| L298N IN4 | GP6 | 9 |
| L298N ENB | GP7 | 10 |
| Motor ground | GND | 8 |
| HC-SR04 TRIG | GP8 | 11 |
| HC-SR04 ECHO | GP9 | 12 |
| HC-SR04 GND | GND | 13 |
| HC-SR04 VCC | VBUS | 40 |

**Mandatory ECHO voltage divider:** Standard HC-SR04 ECHO is a 5 V signal and must never connect directly to Pico GPIO. Put two equal-value 10 kΩ resistors (or two 1 kΩ resistors, or another verified suitable combination) in series from ECHO to ground and connect GP9 to their midpoint. Verify the midpoint stays within Pico GPIO limits. Pico GPIO must not power the motors; verify motor supply voltage, polarity, current capacity, and an accessible cutoff on the physical robot.
