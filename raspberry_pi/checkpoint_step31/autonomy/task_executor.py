import sys
import json
import math
import time
import rclpy

from rclpy.node import Node
from std_msgs.msg import String


class ChittiTaskExecutor(Node):

    def __init__(self, action, target):

        super().__init__('chitti_task_executor')

        self.action = action
        self.target = target

        self.scene = None
        self.safety = None

        self.scene_time = None
        self.safety_time = None

        self.track_id = None

        self.create_subscription(
            String,
            '/chitti/detections',
            self.scene_callback,
            1
        )

        self.create_subscription(
            String,
            '/chitti/safety/status',
            self.safety_callback,
            1
        )

    def scene_callback(self, msg):

        try:
            data = json.loads(msg.data)

            age = (
                time.monotonic_ns()
                - int(data['monotonic_ns'])
            ) / 1e9

            if not 0 <= age <= 1.0:
                raise ValueError("Stale camera data")

            if not isinstance(data['objects'], list):
                raise ValueError("Invalid objects")

            self.scene = data
            self.scene_time = time.monotonic()

        except (ValueError, KeyError, TypeError):

            self.scene = None
            self.scene_time = None

    def safety_callback(self, msg):

        try:
            data = json.loads(msg.data)

            if not isinstance(data, dict):
                raise ValueError("Invalid status")

            self.safety = data
            self.safety_time = time.monotonic()

        except (ValueError, TypeError):

            self.safety = None
            self.safety_time = None

    def fresh_scene(self):

        if (
            self.scene is None
            or self.scene_time is None
        ):
            return False

        age = (
            time.monotonic_ns()
            - int(self.scene['monotonic_ns'])
        ) / 1e9

        return (
            time.monotonic() - self.scene_time <= 1.0
            and 0 <= age <= 1.0
        )

    def safety_check(self):

        if (
            self.safety is None
            or self.safety_time is None
            or time.monotonic()
            - self.safety_time > 0.5
        ):
            return "NO_FRESH_SAFETY_DATA"

        distance = self.safety.get('distance_cm')

        if (
            self.safety.get('sensor_valid') is not True
            or not isinstance(distance, (int, float))
            or not math.isfinite(distance)
            or not 2 <= distance <= 400
        ):
            return "INVALID_DISTANCE"

        if distance <= 30:
            return "OBSTACLE_TOO_CLOSE"

        if (
            self.safety.get('host_locked') is not False
            or self.safety.get('movement_allowed') is not True
        ):
            return "SAFETY_LOCKED"

        return "FRONT_CHECK_PASSED"

    def find_target(self):

        if not self.fresh_scene():
            return None

        matches = []

        for obj in self.scene['objects']:

            if not isinstance(obj, dict):
                continue

            if obj.get('object') != self.target:
                continue

            try:
                confidence = float(obj['confidence'])
                center = float(obj['center_x'])
                track_id = obj['track_id']

                if (
                    not math.isfinite(confidence)
                    or confidence < 0.4
                    or confidence > 1
                    or not 0 <= center <= 1
                    or not isinstance(track_id, int)
                ):
                    continue

                matches.append(obj)

            except (ValueError, KeyError, TypeError):
                continue

        # Retain the initially selected track.
        if self.track_id is not None:

            for obj in matches:

                if obj['track_id'] == self.track_id:
                    return obj

            return None

        if not matches:
            return None

        selected = max(
            matches,
            key=lambda obj: float(obj['confidence'])
        )

        self.track_id = selected['track_id']

        return selected

    def decide(self):

        result = {
            "task": self.action,
            "target": self.target,
            "distance_cm": None,
            "track_id": self.track_id,
            "center_x": None,
            "vision_decision": "HOLD",
            "safety": self.safety_check(),
            "actual_output": "STOP",
            "mode": "DRY_RUN"
        }

        if (
            self.safety is not None
            and self.safety_time is not None
            and time.monotonic()
            - self.safety_time <= 0.5
        ):
            result['distance_cm'] = self.safety.get(
                'distance_cm'
            )

        if self.action == "STOP":

            result['vision_decision'] = "STOP"
            return result

        if not self.fresh_scene():

            result['vision_decision'] = "WAIT_FOR_CAMERA"
            return result

        if self.action in (
            "DESCRIBE_SCENE", "SCAN"
        ):

            result['vision_decision'] = "OBSERVE"

            result['objects'] = [
                obj.get('object')
                for obj in self.scene['objects']
                if isinstance(obj, dict)
            ]

            return result

        obj = self.find_target()

        if obj is None:

            result['vision_decision'] = (
                "TARGET_LOST"
                if self.track_id is not None
                else "TARGET_NOT_VISIBLE"
            )

            return result

        center = float(obj['center_x'])

        result['center_x'] = round(center, 3)
        result['track_id'] = self.track_id

        result['confidence'] = round(
            float(obj['confidence']), 3
        )

        if self.action == "SEARCH_OBJECT":

            result['vision_decision'] = "OBJECT_FOUND"

        elif center < 0.40:

            result['vision_decision'] = "ALIGN_LEFT"

        elif center > 0.60:

            result['vision_decision'] = "ALIGN_RIGHT"

        else:

            result['vision_decision'] = "TARGET_ALIGNED"

        # No motor commands are generated.
        # Front clearance is not target distance.

        return result


def main():

    if len(sys.argv) < 2:
        print("Usage: task_executor.py ACTION [TARGET]")
        return

    action = sys.argv[1].upper()

    target = (
        " ".join(sys.argv[2:]).lower()
        if len(sys.argv) > 2
        else ""
    )

    supported = {
        "SEARCH_OBJECT",
        "APPROACH_OBJECT",
        "FOLLOW_PERSON",
        "DESCRIBE_SCENE",
        "SCAN",
        "STOP"
    }

    if action not in supported:
        print("Task not supported by this executor.")
        return

    if action == "FOLLOW_PERSON":
        target = "person"

    if action in (
        "SEARCH_OBJECT", "APPROACH_OBJECT"
    ) and not target:

        print("An object target is required.")
        return

    rclpy.init(args=[])

    node = ChittiTaskExecutor(action, target)

    print("CHITTI AUTONOMOUS EXECUTOR")
    print("Mode: DRY RUN")
    print("Motor publishing: DISABLED")
    print("Task:", action)
    print("Target:", target)
    print("-" * 40)

    try:

        next_report = time.monotonic()

        while rclpy.ok():

            rclpy.spin_once(
                node,
                timeout_sec=0.1
            )

            now = time.monotonic()

            if now >= next_report:

                result = node.decide()

                print(
                    json.dumps(
                        result,
                        ensure_ascii=False, indent=4
                    ),
                    flush=True
                )

                next_report = now + 0.5

    except KeyboardInterrupt:
        pass

    finally:

        node.destroy_node()
        rclpy.try_shutdown()

        print("\nExecutor stopped.")


if __name__ == '__main__':
    main()
