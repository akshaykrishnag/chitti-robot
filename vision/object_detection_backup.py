
import cv2
import time
from ultralytics import YOLO

# ==============================
# CONFIGURATION
# ==============================

MODEL_NAME = "yolo11n.pt"

STREAM_URL = (
    "http://127.0.0.1:8081/stream"
    "?topic=/image_corrected&type=mjpeg"
)

CONFIDENCE = 0.40
IMAGE_SIZE = 640
DEVICE = "cpu"

# ==============================
# LOAD YOLO MODEL
# ==============================

print("Loading YOLO model...")

model = YOLO(MODEL_NAME)

# ==============================
# CONNECT TO CHITTI CAMERA
# ==============================

cap = cv2.VideoCapture(
    STREAM_URL,
    cv2.CAP_FFMPEG
)

if not cap.isOpened():
    raise RuntimeError(
        "Unable to connect to Chitti camera"
    )

print("Chitti Vision System Started")
print("Press Q to exit")

# ==============================
# OBJECT DETECTION LOOP
# ==============================

try:

    while True:

        start_time = time.perf_counter()

        success, frame = cap.read()

        if not success:
            print("Camera feed disconnected")
            break

        # Run object detection
        results = model.predict(
            frame,
            imgsz=IMAGE_SIZE,
            conf=CONFIDENCE,
            device=DEVICE,
            verbose=False
        )

        # Draw bounding boxes
        annotated_frame = results[0].plot()

        # Count detected objects
        object_count = len(results[0].boxes)

        # Calculate processing FPS
        elapsed = time.perf_counter() - start_time
        fps = 1 / max(elapsed, 0.001)

        # Display status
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
            f"Processing FPS: {fps:.1f}",
            (10, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

        cv2.imshow(
            "Chitti - AI Vision",
            annotated_frame
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

finally:

    cap.release()
    cv2.destroyAllWindows()
    print("Chitti Vision System Stopped")
