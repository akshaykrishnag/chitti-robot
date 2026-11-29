
from machine import Pin, time_pulse_us
import time

# Keep motor outputs disabled during testing
for gpio in range(2, 8):
    Pin(gpio, Pin.OUT, value=0)

# HC-SR04 connections
trigger = Pin(8, Pin.OUT, value=0)
echo = Pin(9, Pin.IN)


def measure_distance():
    trigger.value(0)
    time.sleep_us(5)

    trigger.value(1)
    time.sleep_us(10)
    trigger.value(0)

    try:
        duration = time_pulse_us(echo, 1, 30000)

        if duration <= 0:
            return None

        distance = duration * 0.0343 / 2

        if distance < 2 or distance > 400:
            return None

        return distance

    except OSError:
        return None


print("CHITTI - Ultrasonic Sensor Test")
print("TRIG: GP8")
print("ECHO: GP9")
print("------------------------------")

while True:
    distance = measure_distance()

    if distance is None:
        print("Invalid reading / No echo")
    else:
        print("Distance: {:.2f} cm".format(distance))

    time.sleep_ms(300)
