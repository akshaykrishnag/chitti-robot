import sys
import time
import rclpy

from geometry_msgs.msg import Twist
from task_executor import ChittiTaskExecutor

MIN_CLEARANCE = 60.0
MOVE_DURATION = 0.5
COMMAND_INTERVAL = 0.1


def safety_check(node):

    reason = node.safety_check()

    if reason != "FRONT_CHECK_PASSED":
        return reason

    if node.safety["distance_cm"] <= MIN_CLEARANCE:
        return "INSUFFICIENT_CLEARANCE"

    if not node.fresh_scene():
        return "STALE_CAMERA_DATA"

    if node.action == "APPROACH_OBJECT":

        decision = node.decide()

        if decision["vision_decision"] != "TARGET_ALIGNED":
            return decision["vision_decision"]

    return "OK"


def main():

    action = "MOVE_FORWARD"
    target = ""

    if len(sys.argv) > 1:

        target = " ".join(sys.argv[1:]).lower()
        action = "APPROACH_OBJECT"

    rclpy.init(args=[])

    node = ChittiTaskExecutor(action, target)

    publisher = node.create_publisher(
        Twist,
        "/chitti/bench_cmd_vel",
        1
    )

    print("=" * 40)
    print("CHITTI - MOVEMENT BENCH TEST")
    print("Task:", action)
    print("Target:", target or "None")
    print("Motor battery must be OFF")
    print("=" * 40)

    try:

        # Receive live ROS data
        deadline = time.monotonic() + 2.0

        while time.monotonic() < deadline:
            rclpy.spin_once(
                node,
                timeout_sec=0.05
            )

        reason = safety_check(node)

        if reason != "OK":
            print("Movement blocked:", reason)
            return

        if node.safety.get("actual_direction") != "X":
            print("Movement blocked: motors not idle")
            return

        print("Safety check passed")
        print("Front distance:",
              node.safety["distance_cm"], "cm")

        # One bounded forward movement
        end = time.monotonic() + MOVE_DURATION
        next_command = time.monotonic()

        while rclpy.ok() and time.monotonic() < end:

            rclpy.spin_once(
                node,
                timeout_sec=0.02
            )

            reason = safety_check(node)

            if reason != "OK":
                print("Movement cancelled:", reason)
                break

            now = time.monotonic()

            if now >= end:
                break

            if now >= next_command:

                command = Twist()
                command.linear.x = 0.1

                publisher.publish(command)

                print("Command: FORWARD")

                next_command = now + COMMAND_INTERVAL

    except KeyboardInterrupt:
        print("Cancelled by user")

    finally:

        if rclpy.ok():

            print("Command: STOP")

            # Send multiple stop messages
            for _ in range(5):

                publisher.publish(Twist())

                rclpy.spin_once(
                    node,
                    timeout_sec=0.05
                )

                time.sleep(0.05)

            status = node.safety

            if (
                status is not None
                and node.safety_time is not None
                and time.monotonic() - node.safety_time < 0.5
                and status.get("actual_direction") == "X"
                and status.get("applied_pwm") == 0
            ):
                print("Pico reports motor output stopped")
            else:
                print("Stop telemetry not verified")

        node.destroy_node()
        rclpy.try_shutdown()

        print("Bench test completed")


if __name__ == "__main__":
    main()
