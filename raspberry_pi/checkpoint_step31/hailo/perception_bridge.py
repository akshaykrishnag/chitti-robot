
import json
import time

from pathlib import Path

import rclpy

from rclpy.node import Node
from std_msgs.msg import String


SCENE_FILE = Path("/dev/shm/chitti_scene.json")


class PerceptionBridge(Node):

    def __init__(self):

        super().__init__("chitti_perception_bridge")

        self.publisher = self.create_publisher(
            String,
            "/chitti/detections",
            1
        )

        self.last_timestamp = None

        self.timer = self.create_timer(
            0.1,
            self.publish_detections
        )

        self.get_logger().info(
            "Chitti Perception Bridge Started"
        )

    def publish_detections(self):

        try:

            data = json.loads(
                SCENE_FILE.read_text(encoding="utf-8")
            )

            timestamp = data["monotonic_ns"]

            age = time.monotonic_ns() - timestamp

            # Reject stale detection data
            if age < 0 or age > 1_000_000_000:
                return

            # Prevent duplicate messages
            if timestamp == self.last_timestamp:
                return

            msg = String()

            msg.data = json.dumps(data)

            self.publisher.publish(msg)

            self.last_timestamp = timestamp

        except (OSError, ValueError, KeyError, TypeError):
            return


def main():

    rclpy.init()

    node = PerceptionBridge()

    try:

        rclpy.spin(node)

    except KeyboardInterrupt:

        pass

    finally:

        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":

    main()
