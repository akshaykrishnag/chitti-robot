
import math
import time
import serial
import rclpy

from rclpy.node import Node
from geometry_msgs.msg import Twist


class ChittiMotorDriver(Node):

    def __init__(self, pico):
        super().__init__('chitti_motor_driver')

        self.pico = pico
        self.current_command = 'X'
        self.last_command_time = None
        self.timeout = 0.35

        # Subscribe to ROS velocity commands
        self.subscription = self.create_subscription(
            Twist,
            '/cmd_vel',
            self.cmd_vel_callback,
            1
        )

        # Send serial commands at 10 Hz
        self.timer = self.create_timer(
            0.1,
            self.send_command
        )

        self.get_logger().info(
            'Chitti Motor Driver Ready'
        )

        self.get_logger().info(
            'Listening on /cmd_vel'
        )

    def cmd_vel_callback(self, msg):

        linear = msg.linear.x
        angular = msg.angular.z

        if not (
            math.isfinite(linear)
            and math.isfinite(angular)
        ):
            self.current_command = 'X'

        elif angular > 0.01:
            self.current_command = 'A'

        elif angular < -0.01:
            self.current_command = 'D'

        elif linear > 0.01:
            self.current_command = 'W'

        elif linear < -0.01:
            self.current_command = 'S'

        else:
            self.current_command = 'X'

        self.last_command_time = time.monotonic()

    def send_command(self):

        # Stop if ROS commands are lost
        if (
            self.last_command_time is None
            or time.monotonic()
            - self.last_command_time > self.timeout
        ):
            self.current_command = 'X'

        try:
            self.pico.write(
                self.current_command.encode()
            )

        except serial.SerialException as error:
            self.get_logger().error(str(error))
            raise


def main(args=None):

    rclpy.init(args=args)

    pico = None
    node = None

    try:
        pico = serial.Serial(
            '/dev/ttyACM0',
            115200,
            timeout=0.1,
            write_timeout=0.1,
            exclusive=True
        )

        time.sleep(1)

        # Initially stop and set speed to 40%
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
