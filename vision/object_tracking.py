
import cv2
import time
from collections import defaultdict, deque
from ultralytics import YOLO

# ==============================
# CONFIGURATION
# ==============================

MODEL_NAME = "yolo11n.pt"

STREAM_URL = (
     "http://127.0.0.1:8081/stream"
    "?topic=/image_raw&type=mjpeg"
)

CONFIDENCE = 0.10
IMAGE_SIZE = 416
DEVICE = "cpu"

TRACKER = "bytetrack.yaml"

SHOW_TRAILS = True
TRAIL_LENGTH = 30

# ==============================
# LOAD MODEL
# ==============================

print("Loading YOLO11n...")

model = YOLO(MODEL_NAME)

track_history = defaultdict(
    lambda: deque(maxlen=TRAIL_LENGTH)
)

print("Chitti Object Tracking Started")
print("Tracker: ByteTrack")
print("Press Q to exit")

# ==============================
# START TRACKING
# ==============================

results = model.track(
    source=STREAM_URL,
    stream=True,
    stream_buffer=False,
    persist=True,
    tracker=TRACKER,
    imgsz=IMAGE_SIZE,
    conf=CONFIDENCE,
    device=DEVICE,
    verbose=False
)

previous_time = time.perf_counter()

try:

    for result in results:

        annotated_frame = result.plot()

        tracked_count = 0
        active_ids = set()

        # Check whether tracking IDs exist
        if result.boxes is not None and result.boxes.id is not None:

            boxes = result.boxes.xywh.cpu().tolist()
            track_ids = result.boxes.id.int().cpu().tolist()

            tracked_count = len(track_ids)

            for box, track_id in zip(boxes, track_ids):

                x, y, w, h = box

                center = (int(x), int(y))

                active_ids.add(track_id)

                # Store previous object positions
                track_history[track_id].append(center)

                # Draw movement trail
                if SHOW_TRAILS:

                    points = list(track_history[track_id])

                    for i in range(1, len(points)):

                        cv2.line(
                            annotated_frame,
                            points[i - 1],
                            points[i],
                            (0, 255, 255),
                            2
                        )

                    cv2.circle(
                        annotated_frame,
                        center,
                        4,
                        (0, 255, 0),
                        -1
                    )

        # Remove history of inactive objects
        for old_id in list(track_history):

            if old_id not in active_ids:
                del track_history[old_id]

        # ==============================
        # PERFORMANCE METRICS
        # ==============================

        current_time = time.perf_counter()

        fps = 1 / max(
            current_time - previous_time,
            0.001
        )

        previous_time = current_time

        inference_ms = result.speed["inference"]

        # Status panel
        cv2.rectangle(
            annotated_frame,
            (0, 0),
            (290, 100),
            (0, 0, 0),
            -1
        )

        status = [
            "CHITTI | ByteTrack",
            f"Tracked objects: {tracked_count}",
            f"FPS: {fps:.1f}",
            f"Inference: {inference_ms:.1f} ms"
        ]

        for i, text in enumerate(status):

            cv2.putText(
                annotated_frame,
                text,
                (10, 20 + i * 23),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 255, 0),
                1,
                cv2.LINE_AA
            )

        # Display output
        cv2.imshow(
            "Chitti - Object Tracking",
            annotated_frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:

    results.close()

    cv2.destroyAllWindows()

    print("Chitti Object Tracking Stopped")

