
import cv2
import numpy as np
import time
import threading
import json

from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from hailo_platform import (
    HEF,
    VDevice,
    ConfigureParams,
    HailoStreamInterface,
    HailoSchedulingAlgorithm,
    InferVStreams,
    InputVStreamParams,
    OutputVStreamParams,
    FormatType
)

# =====================================
# CONFIGURATION
# =====================================

MODEL_PATH = Path(__file__).parent / "models/yolov11n.hef"

CAMERA_DEVICE = "/dev/video0"
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480
CAMERA_FPS = 30

CONFIDENCE = 0.40
ROTATION = 0

HOST = "127.0.0.1"
PORT = 8082

SCENE_FILE = Path("/dev/shm/chitti_scene.json")
SCENE_EXPORT_INTERVAL = 0.2

LABELS = (
    "person,bicycle,car,motorcycle,airplane,bus,train,"
    "truck,boat,traffic light,fire hydrant,stop sign,"
    "parking meter,bench,bird,cat,dog,horse,sheep,cow,"
    "elephant,bear,zebra,giraffe,backpack,umbrella,"
    "handbag,tie,suitcase,frisbee,skis,snowboard,"
    "sports ball,kite,baseball bat,baseball glove,"
    "skateboard,surfboard,tennis racket,bottle,"
    "wine glass,cup,fork,knife,spoon,bowl,banana,"
    "apple,sandwich,orange,broccoli,carrot,hot dog,"
    "pizza,donut,cake,chair,couch,potted plant,bed,"
    "dining table,toilet,tv,laptop,mouse,remote,"
    "keyboard,cell phone,microwave,oven,toaster,sink,"
    "refrigerator,book,clock,vase,scissors,teddy bear,"
    "hair drier,toothbrush"
).split(",")

# =====================================
# WEB STREAMING
# =====================================

latest_frame = (0, None)
stop_event = threading.Event()


class VideoHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        pass

    def do_GET(self):

        if self.path == "/":

            page = b"""
            <html>
            <head>
                <title>Chitti AI Vision</title>
            </head>

            <body style="background:#111;color:white;
                         text-align:center;font-family:Arial">

                <h1>CHITTI - AI Vision</h1>

                <p>Hailo-8 | YOLO11n | 26 TOPS | ROS 2</p>

                <img src="/stream"
                     style="width:90%;max-width:960px">

            </body>
            </html>
            """

            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(page)

            return

        if self.path != "/stream":

            self.send_error(404)

            return

        self.send_response(200)

        self.send_header(
            "Content-Type",
            "multipart/x-mixed-replace; boundary=frame"
        )

        self.send_header("Cache-Control", "no-store")
        self.end_headers()

        previous_id = -1

        try:

            while not stop_event.is_set():

                frame_id, jpeg = latest_frame

                if jpeg is None or frame_id == previous_id:

                    time.sleep(0.01)

                    continue

                self.wfile.write(
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n"
                    + f"Content-Length: {len(jpeg)}\r\n\r\n".encode()
                    + jpeg
                    + b"\r\n"
                )

                previous_id = frame_id

        except (OSError, ConnectionError):

            pass


# =====================================
# IMAGE PREPROCESSING
# =====================================

def preprocess(frame, input_width, input_height):

    height, width = frame.shape[:2]

    scale = min(
        input_width / width,
        input_height / height
    )

    new_width = round(width * scale)
    new_height = round(height * scale)

    resized = cv2.resize(
        frame,
        (new_width, new_height)
    )

    pad_x = (input_width - new_width) // 2
    pad_y = (input_height - new_height) // 2

    canvas = np.full(
        (input_height, input_width, 3),
        114,
        dtype=np.uint8
    )

    canvas[
        pad_y:pad_y + new_height,
        pad_x:pad_x + new_width
    ] = resized

    rgb = cv2.cvtColor(
        canvas,
        cv2.COLOR_BGR2RGB
    )

    batch = np.expand_dims(rgb, axis=0)

    return (
        batch,
        new_width / width,
        new_height / height,
        pad_x,
        pad_y
    )


# =====================================
# DETECTION POSTPROCESSING
# =====================================

def draw_detections(
    frame,
    detections,
    input_width,
    input_height,
    scale_x,
    scale_y,
    pad_x,
    pad_y
):

    height, width = frame.shape[:2]

    objects = []

    for class_id, class_detections in enumerate(detections):

        for detection in class_detections:

            y_min, x_min, y_max, x_max, score = detection

            if score < CONFIDENCE:

                continue

            x1 = int(
                (x_min * input_width - pad_x) / scale_x
            )

            y1 = int(
                (y_min * input_height - pad_y) / scale_y
            )

            x2 = int(
                (x_max * input_width - pad_x) / scale_x
            )

            y2 = int(
                (y_max * input_height - pad_y) / scale_y
            )

            x1 = max(0, min(width - 1, x1))
            x2 = max(0, min(width - 1, x2))

            y1 = max(0, min(height - 1, y1))
            y2 = max(0, min(height - 1, y2))

            if x2 <= x1 or y2 <= y1:

                continue

            label = LABELS[class_id]

            # Draw bounding box

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (0, 255, 0),
                2
            )

            # Draw object label

            cv2.putText(
                frame,
                f"{label} {score:.2f}",
                (x1, max(18, y1 - 7)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                2
            )

            # Collect structured object information

            objects.append({

                "class_id": class_id,

                "object": label,

                "confidence": round(float(score), 3),

                "bbox": [x1, y1, x2, y2],

                "center_x": round(
                    (x1 + x2) / (2 * width), 3
                ),

                "center_y": round(
                    (y1 + y2) / (2 * height), 3
                )

            })

    return objects


# =====================================
# STRUCTURED SCENE DATA EXPORT
# =====================================

def export_scene(frame, objects):

    scene_data = {

        "robot": "Chitti",

        "model": "YOLO11n",

        "accelerator": "Hailo-8",

        "processed_at_ns": time.time_ns(),

        "monotonic_ns": time.monotonic_ns(),

        "image_width": frame.shape[1],

        "image_height": frame.shape[0],

        "object_count": len(objects),

        "objects": objects

    }

    temporary_file = SCENE_FILE.with_suffix(".tmp")

    temporary_file.write_text(
        json.dumps(scene_data),
        encoding="utf-8"
    )

    temporary_file.replace(SCENE_FILE)


# =====================================
# MAIN APPLICATION
# =====================================

def main():

    global latest_frame

    print(
        "Loading Hailo YOLO11n...",
        flush=True
    )

    hef = HEF(str(MODEL_PATH))

    input_info = hef.get_input_vstream_infos()[0]

    output_info = hef.get_output_vstream_infos()[0]

    input_height, input_width, channels = input_info.shape

    camera = cv2.VideoCapture(
        CAMERA_DEVICE,
        cv2.CAP_V4L2
    )

    server = None
    server_thread = None

    try:

        if not camera.isOpened():

            raise RuntimeError("Cannot open USB camera")

        camera.set(
            cv2.CAP_PROP_FOURCC,
            cv2.VideoWriter_fourcc(*"YUYV")
        )

        camera.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            CAMERA_WIDTH
        )

        camera.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            CAMERA_HEIGHT
        )

        camera.set(
            cv2.CAP_PROP_FPS,
            CAMERA_FPS
        )

        camera.set(
            cv2.CAP_PROP_BUFFERSIZE,
            1
        )

        params = VDevice.create_params()

        params.scheduling_algorithm = (
            HailoSchedulingAlgorithm.NONE
        )

        with VDevice(params) as device:

            configure_params = ConfigureParams.create_from_hef(
                hef,
                interface=HailoStreamInterface.PCIe
            )

            network_group = device.configure(
                hef,
                configure_params
            )[0]

            input_params = InputVStreamParams.make(
                network_group,
                format_type=FormatType.UINT8
            )

            output_params = OutputVStreamParams.make(
                network_group,
                format_type=FormatType.FLOAT32
            )

            with InferVStreams(
                network_group,
                input_params,
                output_params
            ) as pipeline:

                with network_group.activate(
                    network_group.create_params()
                ):

                    server = ThreadingHTTPServer(
                        (HOST, PORT),
                        VideoHandler
                    )

                    server_thread = threading.Thread(
                        target=server.serve_forever,
                        daemon=True
                    )

                    server_thread.start()

                    print("CHITTI AI HAT Vision Started")

                    print(f"Camera: {CAMERA_DEVICE}")

                    print(
                        f"Camera FPS setting: "
                        f"{camera.get(cv2.CAP_PROP_FPS)}"
                    )

                    print("Model: YOLO11n")

                    print("Accelerator: Hailo-8")

                    print(f"Web server: http://{HOST}:{PORT}")

                    print(f"Scene data: {SCENE_FILE}")

                    print("Press Ctrl+C to stop", flush=True)

                    frame_id = 0

                    frame_count = 0

                    fps = 0.0

                    last_report = time.perf_counter()

                    last_scene_export = 0.0

                    while True:

                        success, frame = camera.read()

                        if not success:

                            raise RuntimeError(
                                "Camera capture failed"
                            )

                        # =============================
                        # IMAGE ROTATION
                        # =============================

                        if ROTATION == 90:

                            frame = cv2.rotate(
                                frame,
                                cv2.ROTATE_90_CLOCKWISE
                            )

                        elif ROTATION == 180:

                            frame = cv2.rotate(
                                frame,
                                cv2.ROTATE_180
                            )

                        elif ROTATION == 270:

                            frame = cv2.rotate(
                                frame,
                                cv2.ROTATE_90_COUNTERCLOCKWISE
                            )

                        # =============================
                        # PREPROCESSING
                        # =============================

                        batch, sx, sy, px, py = preprocess(
                            frame,
                            input_width,
                            input_height
                        )

                        # =============================
                        # HAILO INFERENCE
                        # =============================

                        start = time.perf_counter()

                        result = pipeline.infer({

                            input_info.name: batch

                        })

                        inference_ms = (
                            time.perf_counter() - start
                        ) * 1000

                        detections = result[
                            output_info.name
                        ][0]

                        # =============================
                        # PROCESS DETECTED OBJECTS
                        # =============================

                        objects = draw_detections(

                            frame,

                            detections,

                            input_width,

                            input_height,

                            sx, sy, px, py

                        )

                        count = len(objects)

                        # =============================
                        # EXPORT STRUCTURED DATA
                        # =============================

                        now_scene = time.monotonic()

                        if (
                            now_scene - last_scene_export
                            >= SCENE_EXPORT_INTERVAL
                        ):

                            export_scene(
                                frame,
                                objects
                            )

                            last_scene_export = now_scene

                        # =============================
                        # PERFORMANCE DISPLAY
                        # =============================

                        status = [

                            "CHITTI | HAILO-8",

                            f"FPS: {fps:.1f}",

                            f"Inference: {inference_ms:.1f} ms",

                            f"Objects: {count}",

                            "Scene export: ON"

                        ]

                        cv2.rectangle(
                            frame,
                            (0, 0),
                            (290, 125),
                            (0, 0, 0),
                            -1
                        )

                        for i, line in enumerate(status):

                            cv2.putText(

                                frame,

                                line,

                                (10, 20 + i * 23),

                                cv2.FONT_HERSHEY_SIMPLEX,

                                0.55,

                                (0, 255, 0),

                                1

                            )

                        # =============================
                        # BROWSER VIDEO STREAM
                        # =============================

                        ok, jpeg = cv2.imencode(

                            ".jpg",

                            frame,

                            [cv2.IMWRITE_JPEG_QUALITY, 80]

                        )

                        if ok:

                            frame_id += 1

                            latest_frame = (

                                frame_id,

                                jpeg.tobytes()

                            )

                        # =============================
                        # TERMINAL PERFORMANCE REPORT
                        # =============================

                        frame_count += 1

                        now = time.perf_counter()

                        elapsed = now - last_report

                        if elapsed >= 1.0:

                            fps = frame_count / elapsed

                            print(

                                f"FPS: {fps:.1f} | "

                                f"Inference: {inference_ms:.1f} ms | "

                                f"Objects: {count} | "

                                f"Scene export: ON",

                                flush=True

                            )

                            frame_count = 0

                            last_report = now

    except KeyboardInterrupt:

        print("\nStopping Chitti Vision...")

    finally:

        stop_event.set()

        camera.release()

        if server is not None:

            if server_thread is not None:

                server.shutdown()

            server.server_close()

        SCENE_FILE.unlink(missing_ok=True)

        print("Vision System Stopped")


if __name__ == "__main__":

    main()
