
from machine import Pin, PWM
from time import ticks_ms, ticks_diff, sleep_ms
import sys
import select

# Motor driver GPIO connections
ENA = PWM(Pin(2))
IN1 = Pin(3, Pin.OUT, value=0)
IN2 = Pin(4, Pin.OUT, value=0)

IN3 = Pin(5, Pin.OUT, value=0)
IN4 = Pin(6, Pin.OUT, value=0)
ENB = PWM(Pin(7))

ENA.freq(1000)
ENB.freq(1000)

# Initial speed: 60%
speed = 60
TIMEOUT = 500

def stop():
    ENA.duty_u16(0)
    ENB.duty_u16(0)
    IN1.low()
    IN2.low()
    IN3.low()
    IN4.low()

stop()

def move(a, b, c, d):
    ENA.duty_u16(0)
    ENB.duty_u16(0)

    IN1.value(a)
    IN2.value(b)
    IN3.value(c)
    IN4.value(d)

    duty = int(speed * 65535 / 100)

    ENA.duty_u16(duty)
    ENB.duty_u16(duty)

def forward():
    move(1, 0, 1, 0)

def backward():
    move(0, 1, 0, 1)

def left():
    move(0, 1, 1, 0)

def right():
    move(1, 0, 0, 1)

commands = {
    "W": forward,
    "S": backward,
    "A": left,
    "D": right,
    "X": stop
}

# Monitor USB serial communication
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)

last_command = ticks_ms()
current = "X"

print("Robot Controller Ready")

try:
    while True:

        if poll.poll(0):
            cmd = sys.stdin.read(1).upper()

            if cmd in commands:
                last_command = ticks_ms()

                if cmd != current:
                    stop()
                    sleep_ms(50)
                    commands[cmd]()
                    current = cmd

            elif cmd in "123456789":
                speed = int(cmd) * 10

                if current != "X":
                    commands[current]()

        # Stop if communication is lost
        if ticks_diff(ticks_ms(),
                      last_command) > TIMEOUT:
            stop()
            current = "X"

        sleep_ms(10)

finally:
    stop()
