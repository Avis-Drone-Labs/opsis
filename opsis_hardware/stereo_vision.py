
import cv2
import rclpy
import threading
import time
import numpy as np

from collections import deque
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
from flask import Flask, Response, jsonify

app = Flask(__name__)

latest_frame = None
running = True

stats = {
    "left_features": 0,
    "right_features": 0,
    "matches": 0,
    "inliers": 0,
    "fps": 0,
    "difference": 0,
    "processing_ms": 0
}


class StereoVision(Node):

    def __init__(self):

        super().__init__("stereo_vision")

        self.bridge = CvBridge()

        self.left_buffer = deque(maxlen=5)
        self.right_buffer = deque(maxlen=5)

        self.orb = cv2.ORB_create(nfeatures=500)

        self.matcher = cv2.BFMatcher(
            cv2.NORM_HAMMING
        )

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

        self.count = 0
        self.start = time.monotonic()

        self.create_timer(0.1, self.process_frames)

        self.get_logger().info(
            "Stereo vision started"
        )


    def timestamp(self, msg):

        return (
            msg.header.stamp.sec * 1000000000
            + msg.header.stamp.nanosec
        )


    def left_callback(self, msg):

        self.left_buffer.append(msg)


    def right_callback(self, msg):

        self.right_buffer.append(msg)


    def process_frames(self):

        global latest_frame

        if not self.left_buffer or not self.right_buffer:
            return

        # Find the most recent matching stereo pair

        pair = None

        for left in reversed(self.left_buffer):

            right = min(
                self.right_buffer,
                key=lambda msg: abs(
                    self.timestamp(left)
                    - self.timestamp(msg)
                )
            )

            difference = abs(
                self.timestamp(left)
                - self.timestamp(right)
            ) / 1000000

            if difference <= 5.0:

                pair = (left, right, difference)
                break

        if pair is None:
            return

        left_msg, right_msg, difference = pair

        self.left_buffer.clear()
        self.right_buffer.clear()

        processing_start = time.monotonic()

        left = self.bridge.imgmsg_to_cv2(
            left_msg, desired_encoding="mono8"
        )

        right = self.bridge.imgmsg_to_cv2(
            right_msg, desired_encoding="mono8"
        )

        # ORB feature detection

        kp_left, des_left = self.orb.detectAndCompute(
            left, None
        )

        kp_right, des_right = self.orb.detectAndCompute(
            right, None
        )

        good_matches = []
        inliers = []

        # Feature matching

        if des_left is not None and des_right is not None:

            matches = self.matcher.knnMatch(
                des_left, des_right, k=2
            )

            for match in matches:

                if len(match) == 2:

                    m, n = match

                    if m.distance < 0.75 * n.distance:

                        good_matches.append(m)

        # RANSAC geometric filtering

        if len(good_matches) >= 8:

            points_left = np.float32([
                kp_left[m.queryIdx].pt
                for m in good_matches
            ])

            points_right = np.float32([
                kp_right[m.trainIdx].pt
                for m in good_matches
            ])

            F, mask = cv2.findFundamentalMat(
                points_left,
                points_right,
                cv2.FM_RANSAC,
                2.0,
                0.99
            )

            if mask is not None:

                inliers = [
                    m for m, valid in zip(
                        good_matches, mask.ravel()
                    )
                    if valid
                ]

        # Draw detected features and accepted matches

        display = cv2.drawMatches(
            left,
            kp_left,
            right,
            kp_right,
            inliers[:80],
            None,
            matchColor=(0, 255, 0),
            singlePointColor=(0, 165, 255),
            flags=cv2.DrawMatchesFlags_DEFAULT
        )

        processing_ms = (
            time.monotonic() - processing_start
        ) * 1000

        self.count += 1

        elapsed = time.monotonic() - self.start

        if elapsed >= 1:

            stats["fps"] = round(
                self.count / elapsed, 1
            )

            self.count = 0
            self.start = time.monotonic()

        stats["left_features"] = len(kp_left)
        stats["right_features"] = len(kp_right)
        stats["matches"] = len(good_matches)
        stats["inliers"] = len(inliers)
        stats["difference"] = round(difference, 2)
        stats["processing_ms"] = round(processing_ms, 2)

        success, buffer = cv2.imencode(
            ".jpg",
            display,
            [cv2.IMWRITE_JPEG_QUALITY, 80]
        )

        if success:

            latest_frame = buffer.tobytes()


def generate():

    previous = None

    while running:

        frame = latest_frame

        if frame is None or frame is previous:

            time.sleep(0.01)
            continue

        previous = frame

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + frame + b"\r\n"
        )


@app.route("/stream")
def stream():

    return Response(
        generate(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/stats")
def get_stats():

    return jsonify(stats)


@app.route("/")
def dashboard():

    return """
    <!DOCTYPE html>
    <html>
    <head>

        <title>OPSIS Stereo Vision</title>

        <style>

            body {
                background: #101418;
                color: white;
                font-family: Arial, sans-serif;
                text-align: center;
                padding: 25px;
            }

            h1 {
                color: #4ade80;
                letter-spacing: 8px;
            }

            .stats {
                display: grid;
                grid-template-columns:
                    repeat(auto-fit, minmax(150px, 1fr));
                gap: 15px;
                margin: 25px 0;
            }

            .card {
                background: #1c2229;
                border: 1px solid #39434d;
                padding: 20px;
                border-radius: 10px;
            }

            .value {
                color: #4ade80;
                font-size: 30px;
                margin-top: 10px;
            }

            img {
                width: 100%;
                max-width: 1280px;
                border: 1px solid #39434d;
                border-radius: 10px;
            }

        </style>

    </head>

    <body>

        <h1>OPSIS</h1>
        <h2>Stereo Vision Dashboard</h2>

        <p>ROS2 | ORB | RANSAC | Raspberry Pi 4</p>

        <div class="stats">

            <div class="card">
                Left Features
                <div class="value" id="left">0</div>
            </div>

            <div class="card">
                Right Features
                <div class="value" id="right">0</div>
            </div>

            <div class="card">
                Feature Matches
                <div class="value" id="matches">0</div>
            </div>

            <div class="card">
                RANSAC Inliers
                <div class="value" id="inliers">0</div>
            </div>

            <div class="card">
                Processing FPS
                <div class="value" id="fps">0</div>
            </div>

            <div class="card">
                Timestamp Difference
                <div class="value" id="difference">0</div>
            </div>

            <div class="card">
                Processing Time
                <div class="value" id="processing">0</div>
            </div>

        </div>

        <h2>LEFT CAMERA | RIGHT CAMERA</h2>

        <img src="/stream">

        <p>Green lines: RANSAC inlier matches</p>
        <p>Orange points: Detected unmatched features</p>

        <script>

            setInterval(async () => {

                const response = await fetch("/stats");
                const data = await response.json();

                document.getElementById("left").innerText =
                    data.left_features;

                document.getElementById("right").innerText =
                    data.right_features;

                document.getElementById("matches").innerText =
                    data.matches;

                document.getElementById("inliers").innerText =
                    data.inliers;

                document.getElementById("fps").innerText =
                    data.fps;

                document.getElementById("difference").innerText =
                    data.difference + " ms";

                document.getElementById("processing").innerText =
                    data.processing_ms + " ms";

            }, 500);

        </script>

    </body>
    </html>
    """


def main():

    global running

    rclpy.init()

    node = StereoVision()

    threading.Thread(
        target=lambda: app.run(
            host="127.0.0.1",
            port=5000,
            threaded=True,
            use_reloader=False
        ),
        daemon=True
    ).start()

    try:

        rclpy.spin(node)

    except KeyboardInterrupt:

        pass

    finally:

        running = False

        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":

    main()
