
import cv2
import time
import threading
from flask import Flask, Response, render_template_string

app = Flask(__name__)

WIDTH = 640
HEIGHT = 480
FPS = 60

frames = [None, None]
frame_rates = [0, 0]


def camera_capture(index, device):

    cap = cv2.VideoCapture(device, cv2.CAP_V4L2)

    cap.set(cv2.CAP_PROP_FOURCC,
            cv2.VideoWriter_fourcc(*"MJPG"))

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)
    cap.set(cv2.CAP_PROP_FPS, FPS)

    if not cap.isOpened():
        print(f"Camera {index + 1} failed to open")
        return

    print(f"Camera {index + 1} connected")

    count = 0
    start = time.monotonic()

    while True:

        ret, frame = cap.read()

        if not ret:
            time.sleep(0.01)
            continue

        count += 1
        elapsed = time.monotonic() - start

        if elapsed >= 1:
            frame_rates[index] = count / elapsed
            count = 0
            start = time.monotonic()

        cv2.putText(
            frame,
            f"FPS: {frame_rates[index]:.1f}",
            (15, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2
        )

        success, buffer = cv2.imencode(
            ".jpg", frame,
            [cv2.IMWRITE_JPEG_QUALITY, 75]
        )

        if success:
            frames[index] = buffer.tobytes()


def generate(index):

    previous_frame = None

    while True:

        frame = frames[index]

        if frame is None or frame is previous_frame:
            time.sleep(0.002)
            continue

        previous_frame = frame

        yield (
            b"--frame\r\n"
            b"Content-Type: image/jpeg\r\n\r\n"
            + frame + b"\r\n"
        )


@app.route("/left")
def left():
    return Response(
        generate(0),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/right")
def right():
    return Response(
        generate(1),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/")
def dashboard():

    return render_template_string("""
    <!DOCTYPE html>
    <html>
    <head>
        <title>OPSIS Camera Test</title>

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
                letter-spacing: 5px;
            }

            .cameras {
                display: flex;
                justify-content: center;
                gap: 20px;
                flex-wrap: wrap;
            }

            .camera {
                background: #1c2229;
                border: 1px solid #39434d;
                border-radius: 10px;
                padding: 15px;
                width: 45%;
                min-width: 280px;
            }

            img {
                width: 100%;
                border-radius: 5px;
            }

            .status {
                color: #4ade80;
            }
        </style>
    </head>

    <body>

        <h1>OPSIS</h1>
        <h2>Stereo Camera Testing Dashboard</h2>

        <p class="status">
            Raspberry Pi 4 | 640 x 480 | Target: 60 FPS
        </p>

        <div class="cameras">

            <div class="camera">
                <h2>LEFT CAMERA</h2>
                <img src="/left">
                <p>/dev/video0</p>
            </div>

            <div class="camera">
                <h2>RIGHT CAMERA</h2>
                <img src="/right">
                <p>/dev/video2</p>
            </div>

        </div>

    </body>
    </html>
    """)


if __name__ == "__main__":

    threading.Thread(
        target=camera_capture,
        args=(0, "/dev/video0"),
        daemon=True
    ).start()

    threading.Thread(
        target=camera_capture,
        args=(1, "/dev/video2"),
        daemon=True
    ).start()

    app.run(
        host="127.0.0.1",
        port=5000,
        threaded=True,
        use_reloader=False
    )
