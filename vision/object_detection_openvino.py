
import cv2
import time
from ultralytics import YOLO

# ==============================
# CONFIGURATION
# ==============================

MODEL_NAME = "yolo11n_openvino_model"

STREAM_URL = (
    "http://127.0.0.1:8081/stream"
    "?topic=/image_corrected&type=mjpeg"
)

CONFIDENCE = 0.40
IMAGE_SIZE = 416
DEVICE = "cpu"

# ==============================
# LOAD MODEL
# ==============================

print("Loading YOLO model...")
model = YOLO(MODEL_NAME)

print("Chitti Optimized AI Vision Started")
print("Press Q to exit")

# ==============================
# LOW-LATENCY STREAM
# ==============================

results = model.predict(
    source=STREAM_URL,
    stream=True,
    stream_buffer=False,
    imgsz=IMAGE_SIZE,
    conf=CONFIDENCE,
    device=DEVICE,
    verbose=False
)

previous_time = time.perf_counter()

try:

    for result in results:

        annotated_frame = result.plot()

        object_count = len(result.boxes)

        current_time = time.perf_counter()

        fps = 1 / max(
            current_time - previous_time,
            0.001
        )

        previous_time = current_time

        inference_ms = result.speed["inference"]

        cv2.putText(
            annotated_frame,
            f"CHITTI | Objects: {object_count}",
            (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

        cv2.putText(
            annotated_frame,
            f"FPS: {fps:.1f}",
            (10, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

        cv2.putText(
            annotated_frame,
            f"Inference: {inference_ms:.1f} ms",
            (10, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

        cv2.imshow(
            "Chitti - Optimized AI Vision",
            annotated_frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:

    results.close()
    cv2.destroyAllWindows()
    print("Chitti Vision System Stopped")
