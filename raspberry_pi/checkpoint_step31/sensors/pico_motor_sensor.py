
from machine import Pin, PWM, time_pulse_us
from time import ticks_ms, ticks_diff, sleep_ms, sleep_us
import sys
import select

# ==========================================
# MOTOR DRIVER - EXISTING CONNECTIONS
# ==========================================

ENA = PWM(Pin(2, Pin.OUT, value=0))
ENA.duty_u16(0)

IN1 = Pin(3, Pin.OUT, value=0)
IN2 = Pin(4, Pin.OUT, value=0)
IN3 = Pin(5, Pin.OUT, value=0)
IN4 = Pin(6, Pin.OUT, value=0)

ENB = PWM(Pin(7, Pin.OUT, value=0))
ENB.duty_u16(0)

ENA.freq(1000)
ENB.freq(1000)

# ==========================================
# HC-SR04 ULTRASONIC SENSOR
# ==========================================

trigger = Pin(8, Pin.OUT, value=0)
echo = Pin(9, Pin.IN)

STOP_DISTANCE = 30
SLOW_DISTANCE = 60
RESUME_DISTANCE = 40

SENSOR_INTERVAL = 100
SENSOR_TIMEOUT = 250
ECHO_TIMEOUT = 30000

# ==========================================
# MOTOR SETTINGS
# ==========================================

speed = 60
MAX_SPEED = 40
SLOW_SPEED = 25

TIMEOUT = 500
DIRECTION_DELAY = 50

directions = {
    "W": (1, 0, 1, 0),
    "S": (0, 1, 0, 1),
    "A": (0, 1, 1, 0),
    "D": (1, 0, 0, 1)
}

current = "X"
requested = "X"
actual_speed = 0

armed = False
distance = None

last_command = ticks_ms()
last_stop = ticks_ms()
last_ping = None
last_sample = None

# ==========================================
# MOTOR CONTROL
# ==========================================

def stop():
    global current, actual_speed, last_stop

    ENA.duty_u16(0)
    ENB.duty_u16(0)

    IN1.low()
    IN2.low()
    IN3.low()
    IN4.low()

    if current != "X":
        last_stop = ticks_ms()

    current = "X"
    actual_speed = 0


def move(command, motor_speed):
    global current, actual_speed

    a, b, c, d = directions[command]

    ENA.duty_u16(0)
    ENB.duty_u16(0)

    IN1.value(a)
    IN2.value(b)
    IN3.value(c)
    IN4.value(d)

    duty = int(motor_speed * 65535 / 100)

    ENA.duty_u16(duty)
    ENB.duty_u16(duty)

    current = command
    actual_speed = motor_speed


def safety_stop():
    global armed, requested

    stop()
    armed = False
    requested = "X"


# ==========================================
# DISTANCE MEASUREMENT
# ==========================================

def measure_distance():

    trigger.low()

    if echo.value():
        return None

    sleep_us(5)
    trigger.high()
    sleep_us(10)
    trigger.low()

    try:
        duration = time_pulse_us(
            echo, 1, ECHO_TIMEOUT
        )

        if duration <= 0:
            return None

        cm = duration * 0.0343 / 2

        if cm < 2 or cm > 400:
            return None

        return cm

    except OSError:
        return None


def sensor_valid():

    if distance is None:
        return False

    if last_sample is None:
        return False

    if ticks_diff(ticks_ms(),
                  last_sample) > SENSOR_TIMEOUT:
        return False

    return True


def enforce_safety():

    if not sensor_valid():
        safety_stop()
        return

    if distance <= STOP_DISTANCE:
        safety_stop()
        return

    if requested != "X":
        if ticks_diff(ticks_ms(),
                      last_command) > TIMEOUT:
            safety_stop()


# ==========================================
# SERIAL COMMUNICATION
# ==========================================

poll = select.poll()
poll.register(sys.stdin, select.POLLIN)


def report_status():

    if sensor_valid():
        value = "{:.2f}".format(distance)
    else:
        value = "INVALID"

    print("DIST,{},{},{},{},{}".format(
        value,
        int(armed),
        requested,
        current,
        actual_speed
    ))


# ==========================================
# MAIN CONTROL LOOP
# ==========================================

stop()

try:

    print("CHITTI Motor and Sensor Controller Ready")

    while True:

        now = ticks_ms()

        # Check watchdog before measuring
        if requested != "X":
            if ticks_diff(now,
                          last_command) > TIMEOUT:
                safety_stop()

        # Read ultrasonic sensor
        if (last_ping is None or
            ticks_diff(now,
                       last_ping) >= SENSOR_INTERVAL):

            last_ping = now
            distance = measure_distance()
            last_sample = ticks_ms()

        # Enforce obstacle protection
        enforce_safety()

        report_pending = False

        # Process serial commands
        for _ in range(16):

            events = poll.poll(0)

            if not events:
                break

            if not (events[0][1] & select.POLLIN):
                break

            cmd = sys.stdin.read(1).upper()

            if not cmd:
                break

            if cmd == "X":

                stop()
                requested = "X"
                last_command = ticks_ms()

                # Explicit stop command rearms
                # movement only if the path is clear
                armed = (
                    sensor_valid()
                    and distance >= RESUME_DISTANCE
                )

            elif cmd in directions:

                last_command = ticks_ms()

                if armed and sensor_valid():
                    requested = cmd
                else:
                    safety_stop()

            elif cmd in "123456789":

                speed = int(cmd) * 10

            elif cmd == "?":

                report_pending = True

        # Check safety again before movement
        enforce_safety()

        if not armed or requested == "X":

            stop()

        else:

            target_speed = min(speed, MAX_SPEED)

            if requested == "W":
                if distance <= SLOW_DISTANCE:
                    target_speed = min(
                        target_speed,
                        SLOW_SPEED
                    )

            # Stop before changing direction
            if current != requested:

                if current != "X":
                    stop()

                if ticks_diff(
                    ticks_ms(),
                    last_stop
                ) >= DIRECTION_DELAY:

                    move(requested, target_speed)

            elif actual_speed != target_speed:

                move(requested, target_speed)

        # Send telemetry only when requested
        if report_pending:
            report_status()

        sleep_ms(5)

finally:
    stop()
