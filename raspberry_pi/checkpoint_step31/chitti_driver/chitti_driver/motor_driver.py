
import math
import time
import json
import serial
import rclpy

from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import Float32, String
from std_srvs.srv import Trigger


class ChittiMotorDriver(Node):

    def __init__(self, pico):
        super().__init__('chitti_motor_driver')

        self.pico = pico

        self.current_command = 'X'
        self.last_command_time = None
        self.timeout = 0.35

        self.host_locked = True
        self.rearm_requested = False
        self.lock_reason = 'STARTUP'

        self.distance_cm = None
        self.pico_armed = False
        self.pico_requested = 'X'
        self.pico_current = 'X'
        self.applied_pwm = 0

        self.last_status_time = None

        # Existing motor command subscriber
        self.subscription = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_vel_callback,
            1
        )

        self.rearm_service = self.create_service(
            Trigger,
            '/chitti/safety/rearm',
            self.rearm_callback
        )

        # Ultrasonic distance publisher (metres)
        self.distance_publisher = self.create_publisher(
            Float32,
            '/chitti/distance/front',
            1
        )

        # Safety and motor status publisher
        self.safety_publisher = self.create_publisher(
            String,
            '/chitti/safety/status',
            1
        )

        # Serial communication at nominal 10 Hz
        self.timer = self.create_timer(
            0.1,
            self.send_command
        )

        self.get_logger().info(
            'Chitti Motor and Sensor Driver Ready'
        )

        self.get_logger().info(
            'Movement locked. Use dedicated rearm service.'
        )

    # ======================================
    # SAFETY LOCK
    # ======================================

    def lock_movement(self, reason):

        if not self.host_locked or self.lock_reason != reason:
            self.get_logger().warn(
                'Movement locked: ' + reason
            )

        self.host_locked = True
        self.rearm_requested = False
        self.current_command = 'X'
        self.lock_reason = reason

    def rearm_callback(self, request, response):

        if not self.host_locked:
            response.success = False
            response.message = 'Already enabled'
            return response

        if not self.clearance_available():
            response.success = False
            response.message = 'Insufficient clearance or invalid status'
            return response

        self.rearm_requested = True

        response.success = True
        response.message = 'Rearm requested; check safety status'
        return response

    def clearance_available(self):

        return (
            self.last_status_time is not None
            and time.monotonic()
            - self.last_status_time <= 0.35
            and self.distance_cm is not None
            and self.distance_cm >= 40
            and self.pico_armed
            and self.pico_current == 'X'
        )

    # ======================================
    # ROS MOVEMENT COMMANDS
    # ======================================

    def cmd_vel_callback(self, msg):

        linear = msg.linear.x
        angular = msg.angular.z

        self.last_command_time = time.monotonic()

        if not (
            math.isfinite(linear)
            and math.isfinite(angular)
        ):
            self.lock_movement('INVALID_ROS_COMMAND')
            return

        if angular > 0.01:
            command = 'A'

        elif angular < -0.01:
            command = 'D'

        elif linear > 0.01:
            command = 'W'

        elif linear < -0.01:
            command = 'S'

        else:
            command = 'X'

        # Explicit stop command can request rearming
        if command == 'X':

            self.current_command = 'X'

            return

        # Ignore movement while safety lock is active
        if self.host_locked:
            self.current_command = 'X'
            return

        self.current_command = command

    # ======================================
    # PICO TELEMETRY
    # ======================================

    def read_status(self):

        raw = self.pico.read_until(
            expected=b'\n',
            size=96
        )

        if not raw.endswith(b'\n'):
            raise ValueError('Missing or incomplete Pico response')

        line = raw.decode('ascii').strip()
        parts = line.split(',')

        if len(parts) != 6 or parts[0] != 'DIST':
            raise ValueError(
                'Unexpected Pico response: ' + line
            )

        if parts[1] == 'INVALID':
            distance = None
        else:
            distance = float(parts[1])

            if not (
                math.isfinite(distance)
                and 2 <= distance <= 400
            ):
                raise ValueError('Invalid distance value')

        if parts[2] not in ('0', '1'):
            raise ValueError('Invalid armed state')

        if parts[3] not in ('W', 'A', 'S', 'D', 'X'):
            raise ValueError('Invalid requested direction')

        if parts[4] not in ('W', 'A', 'S', 'D', 'X'):
            raise ValueError('Invalid motor direction')

        pwm = int(parts[5])

        if not 0 <= pwm <= 40:
            raise ValueError('Invalid PWM value')

        if parts[4] == 'X' and pwm != 0:
            raise ValueError('Inconsistent motor status')

        if parts[2] == '0' and (
            parts[4] != 'X' or pwm != 0
        ):
            raise ValueError('Unsafe motor status')

        self.distance_cm = distance
        self.pico_armed = parts[2] == '1'
        self.pico_requested = parts[3]
        self.pico_current = parts[4]
        self.applied_pwm = pwm

        self.last_status_time = time.monotonic()

    # ======================================
    # ROS SENSOR PUBLISHING
    # ======================================

    def publish_status(self):

        distance_msg = Float32()

        if self.distance_cm is None:
            distance_msg.data = float('nan')
        else:
            distance_msg.data = float(
                self.distance_cm / 100.0
            )

        self.distance_publisher.publish(distance_msg)

        status = {
            'distance_cm': self.distance_cm,
            'sensor_valid': self.distance_cm is not None,
            'pico_armed': self.pico_armed,
            'host_locked': self.host_locked,
            'movement_allowed': (
                not self.host_locked
                and self.pico_armed
                and self.distance_cm is not None
                and self.distance_cm > 30
            ),
            'lock_reason': self.lock_reason,
            'requested_direction': self.pico_requested,
            'actual_direction': self.pico_current,
            'applied_pwm': self.applied_pwm
        }

        status_msg = String()
        status_msg.data = json.dumps(status)

        self.safety_publisher.publish(status_msg)

    # ======================================
    # SERIAL CONTROL LOOP
    # ======================================

    def send_command(self):

        # ROS command watchdog
        if self.current_command != 'X':

            if (
                self.last_command_time is None
                or time.monotonic()
                - self.last_command_time > self.timeout
            ):
                self.lock_movement('ROS_WATCHDOG')

        command = (
            'X' if self.host_locked
            else self.current_command
        )

        try:

            # Send movement and request sensor status
            packet = (command + '?').encode('ascii')

            if self.pico.write(packet) != len(packet):
                raise serial.SerialException(
                    'Incomplete serial write'
                )

            self.read_status()

            # Independent host-side safety checks
            if self.distance_cm is None:
                self.lock_movement('SENSOR_INVALID')

            elif self.distance_cm <= 30:
                self.lock_movement('OBSTACLE_DETECTED')

            elif not self.pico_armed:
                self.lock_movement('PICO_SAFETY_LOCK')

            elif self.pico_requested != command:
                self.lock_movement('COMMAND_MISMATCH')

            elif (
                self.host_locked
                and self.rearm_requested
                and command == 'X'
                and self.clearance_available()
            ):
                self.host_locked = False
                self.rearm_requested = False
                self.lock_reason = 'NONE'

                self.get_logger().info(
                    'Movement enabled'
                )

            # Stop if the host detects a safety fault
            if self.host_locked and command != 'X':
                self.pico.write(b'X')

            self.publish_status()

        except (
            serial.SerialException,
            ValueError,
            UnicodeError
        ) as error:

            self.lock_movement('SERIAL_FAULT')

            self.distance_cm = None
            self.pico_armed = False
            self.last_status_time = None

            try:
                self.pico.write(b'X')
            except serial.SerialException:
                pass

            self.publish_status()

            self.get_logger().error(str(error))

            # Do not resume automatically after serial failure
            raise


# ==========================================
# MAIN PROGRAM
# ==========================================

def main(args=None):

    rclpy.init(args=args)

    pico = None
    node = None

    try:
        pico = serial.Serial(
            '/dev/ttyACM0',
            115200,
            timeout=0.15,
            write_timeout=0.1,
            exclusive=True
        )

        time.sleep(1)
        pico.reset_input_buffer()

        # Stop and set requested PWM to 40%
        pico.write(b'X4')

        node = ChittiMotorDriver(pico)

        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:

        if pico is not None:

            try:
                pico.write(b'X')

            except serial.SerialException:
                pass

            finally:
                pico.close()

        if node is not None:
            node.destroy_node()

        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
