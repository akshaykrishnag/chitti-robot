
import cv2
import rclpy

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rcl_interfaces.msg import ParameterDescriptor, IntegerRange
from sensor_msgs.msg import Image
from cv_bridge import CvBridge


class ImageRotation(Node):

    def __init__(self):
        super().__init__('image_rotation')

        self.bridge = CvBridge()

        # Configurable clockwise rotation in degrees
        self.declare_parameter(
            'rotation',
            90,
            ParameterDescriptor(
                description='Clockwise image rotation',
                integer_range=[
                    IntegerRange(
                        from_value=0,
                        to_value=270,
                        step=90
                    )
                ]
            )
        )

        # Receive original camera images
        self.subscription = self.create_subscription(
            Image,
            '/image_raw',
            self.image_callback,
            qos_profile_sensor_data
        )

        # Publish corrected camera images
        self.publisher = self.create_publisher(
            Image,
            '/image_corrected',
            1
        )

        self.get_logger().info(
            'Chitti Image Rotation Node Started'
        )

        self.get_logger().info(
            'Input: /image_raw'
        )

        self.get_logger().info(
            'Output: /image_corrected'
        )

    def image_callback(self, msg):

        # Read the current rotation parameter
        rotation = self.get_parameter('rotation').value

        frame = self.bridge.imgmsg_to_cv2(
            msg,
            desired_encoding='passthrough'
        )

        if rotation == 90:
            frame = cv2.rotate(
                frame,
                cv2.ROTATE_90_CLOCKWISE
            )

        elif rotation == 180:
            frame = cv2.rotate(
                frame,
                cv2.ROTATE_180
            )

        elif rotation == 270:
            frame = cv2.rotate(
                frame,
                cv2.ROTATE_90_COUNTERCLOCKWISE
            )

        # Rotation 0 leaves the image unchanged

        corrected_msg = self.bridge.cv2_to_imgmsg(
            frame,
            encoding=msg.encoding
        )

        corrected_msg.header.stamp = msg.header.stamp
        corrected_msg.header.frame_id = (
            'camera_upright_optical_frame'
        )

        self.publisher.publish(corrected_msg)


def main(args=None):

    rclpy.init(args=args)

    node = ImageRotation()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
