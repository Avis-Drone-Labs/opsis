
import cv2
import rclpy
import threading
import time

from collections import deque
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from cv_bridge import CvBridge


class StereoCameraNode(Node):

    def __init__(self):

        super().__init__("stereo_camera_node")

        self.bridge = CvBridge()
        self.running = True

        # Camera settings
        self.width = 640
        self.height = 480
        self.capture_fps = 60
        self.publish_fps = 30

        # Maximum timestamp difference in milliseconds
        self.max_difference = 5.0

        # Camera buffers
        self.left_buffer = deque(maxlen=10)
        self.right_buffer = deque(maxlen=10)

        self.lock = threading.Lock()

        # Statistics
        self.paired = 0
        self.published = 0
        self.left_dropped = 0
        self.right_dropped = 0

        self.differences = deque(maxlen=100)

        self.start_time = time.monotonic()
        self.last_publish = 0

        # ROS2 publishers
        self.left_pub = self.create_publisher(
            Image,
            "/camera/left/image_raw",
            qos_profile_sensor_data
        )

        self.right_pub = self.create_publisher(
            Image,
            "/camera/right/image_raw",
            qos_profile_sensor_data
        )

        # Camera capture threads
        self.left_thread = threading.Thread(
            target=self.capture_camera,
            args=("/dev/video0", self.left_buffer, "left")
        )

        self.right_thread = threading.Thread(
            target=self.capture_camera,
            args=("/dev/video2", self.right_buffer, "right")
        )

        self.left_thread.start()
        self.right_thread.start()

        # Stereo pairing
        self.create_timer(0.002, self.pair_frames)

        # Statistics every second
        self.create_timer(1.0, self.report)


    def capture_camera(self, device, buffer, side):

        cap = cv2.VideoCapture(device, cv2.CAP_V4L2)

        cap.set(
            cv2.CAP_PROP_FOURCC,
            cv2.VideoWriter_fourcc(*"MJPG")
        )

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        cap.set(cv2.CAP_PROP_FPS, self.capture_fps)

        if not cap.isOpened():

            self.get_logger().error(
                f"Failed to open {device}"
            )

            cap.release()
            return

        self.get_logger().info(f"Connected: {device}")

        try:

            while self.running and rclpy.ok():

                ret, frame = cap.read()
                timestamp = self.get_clock().now()

                if not ret:

                    time.sleep(0.01)
                    continue

                # Convert to grayscale
                gray = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2GRAY
                )

                # Rotate both cameras by 180 degrees
                gray = cv2.rotate(
                    gray,
                    cv2.ROTATE_180
                )

                with self.lock:

                    if len(buffer) == buffer.maxlen:

                        if side == "left":
                            self.left_dropped += 1
                        else:
                            self.right_dropped += 1

                    buffer.append((timestamp, gray))

        finally:

            cap.release()


    def pair_frames(self):

        while self.running and rclpy.ok():

            with self.lock:

                if not self.left_buffer:
                    return

                if not self.right_buffer:
                    return

                left_time, left_frame = self.left_buffer[0]
                right_time, right_frame = self.right_buffer[0]

                difference = (
                    left_time.nanoseconds
                    - right_time.nanoseconds
                ) / 1000000

                if abs(difference) <= self.max_difference:

                    self.left_buffer.popleft()
                    self.right_buffer.popleft()

                    self.paired += 1

                    self.differences.append(
                        abs(difference)
                    )

                elif difference < 0:

                    self.left_buffer.popleft()
                    self.left_dropped += 1
                    continue

                else:

                    self.right_buffer.popleft()
                    self.right_dropped += 1
                    continue

            now = time.monotonic()

            # Limit publishing rate for both cameras together
            if now - self.last_publish < 1 / self.publish_fps:
                continue

            self.last_publish = now

            left_msg = self.bridge.cv2_to_imgmsg(
                left_frame,
                encoding="mono8"
            )

            right_msg = self.bridge.cv2_to_imgmsg(
                right_frame,
                encoding="mono8"
            )

            # Preserve original timestamps
            left_msg.header.stamp = left_time.to_msg()
            right_msg.header.stamp = right_time.to_msg()

            left_msg.header.frame_id = "left_camera_optical_frame"
            right_msg.header.frame_id = "right_camera_optical_frame"

            self.left_pub.publish(left_msg)
            self.right_pub.publish(right_msg)

            self.published += 1


    def report(self):

        elapsed = time.monotonic() - self.start_time

        if self.differences:

            average = sum(self.differences) / len(self.differences)
            maximum = max(self.differences)

        else:

            average = 0
            maximum = 0

        with self.lock:

            left_dropped = self.left_dropped
            right_dropped = self.right_dropped

            self.left_dropped = 0
            self.right_dropped = 0

        print(
            f"Paired: {self.paired / elapsed:.1f} FPS | "
            f"Published: {self.published / elapsed:.1f} FPS | "
            f"Avg difference: {average:.2f} ms | "
            f"Max: {maximum:.2f} ms | "
            f"Rejected L/R: {left_dropped}/{right_dropped}",
            flush=True
        )

        self.paired = 0
        self.published = 0
        self.start_time = time.monotonic()


def main():

    rclpy.init()

    node = StereoCameraNode()

    try:

        rclpy.spin(node)

    except KeyboardInterrupt:

        pass

    finally:

        node.running = False

        node.left_thread.join()
        node.right_thread.join()

        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":

    main()
