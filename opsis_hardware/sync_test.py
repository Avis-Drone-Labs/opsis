
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from collections import deque


class SyncTest(Node):

    def __init__(self):

        super().__init__("sync_test")

        self.right_times = deque(maxlen=20)
        self.left_times = deque(maxlen=20)

        self.differences = deque(maxlen=100)

        self.create_subscription(
            Image,
            "/camera/left/image_raw",
            self.left_callback,
            qos_profile_sensor_data
        )

        self.create_subscription(
            Image,
            "/camera/right/image_raw",
            self.right_callback,
            qos_profile_sensor_data
        )

        self.create_timer(1.0, self.report)


    def get_timestamp(self, msg):

        return (
            msg.header.stamp.sec * 1000000000
            + msg.header.stamp.nanosec
        )


    def left_callback(self, msg):

        self.left_times.append(
            self.get_timestamp(msg)
        )


    def right_callback(self, msg):

        self.right_times.append(
            self.get_timestamp(msg)
        )

        while self.left_times:

            left = self.left_times[0]

            if self.right_times[-1] < left:
                break

            self.left_times.popleft()

            difference = min(
                abs(left - right)
                for right in self.right_times
            ) / 1000000

            self.differences.append(difference)


    def report(self):

        if not self.differences:
            return

        average = sum(self.differences) / len(self.differences)

        print(
            f"Average: {average:.2f} ms | "
            f"Min: {min(self.differences):.2f} ms | "
            f"Max: {max(self.differences):.2f} ms",
            flush=True
        )


def main():

    rclpy.init()

    node = SyncTest()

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
