
import cv2
import json
import base64
import os

from pathlib import Path

import hailo_tracking as tracking
import hailo_detection_ros as detector


# =====================================
# CONFIGURATION
# =====================================

OBSERVATION_FILE = Path(
    "/dev/shm/chitti_observation.json"
)

JPEG_QUALITY = 85

latest_raw_frame = None

original_export = detector.export_scene


# =====================================
# CAPTURE CLEAN CAMERA FRAME
# =====================================

def draw_and_capture(frame, *args, **kwargs):

    global latest_raw_frame

    # Preserve the image before drawing boxes.

    latest_raw_frame = frame.copy()

    # Continue using our working ByteTrack system.

    return tracking.draw_tracked_objects(
        frame,
        *args,
        **kwargs
    )


# =====================================
# EXPORT COMPLETE VISUAL OBSERVATION
# =====================================

def export_observation(frame, objects):

    # Preserve the existing ROS scene export.

    original_export(frame, objects)

    if latest_raw_frame is None:
        return

    scene = json.loads(
        detector.SCENE_FILE.read_text(
            encoding="utf-8"
        )
    )

    # Convert clean camera image into JPEG.

    success, jpeg = cv2.imencode(
        ".jpg",
        latest_raw_frame,
        [
            cv2.IMWRITE_JPEG_QUALITY,
            JPEG_QUALITY
        ]
    )

    if not success:
        return

    # Encode image for future VLM requests.

    image_base64 = base64.b64encode(
        jpeg.tobytes()
    ).decode("ascii")

    observation = {

        "robot": "Chitti",

        "scene": scene,

        "image_format": "jpeg",

        "image_base64": image_base64

    }

    # Atomic file update in RAM.

    temporary_file = OBSERVATION_FILE.with_suffix(
        ".tmp"
    )

    temporary_file.write_text(
        json.dumps(observation),
        encoding="utf-8"
    )

    temporary_file.replace(
        OBSERVATION_FILE
    )


# =====================================
# START COMPLETE PERCEPTION SYSTEM
# =====================================

if __name__ == "__main__":

    # Restrict newly created files to our user.

    os.umask(0o077)

    OBSERVATION_FILE.unlink(missing_ok=True)

    print("CHITTI - Advanced Visual Perception")
    print("Detection: Hailo-8")
    print("Tracking: ByteTrack")
    print("ROS 2: Enabled through perception bridge")
    print("VLM Observation: Enabled")

    detector.draw_detections = draw_and_capture

    detector.export_scene = export_observation

    try:

        detector.main()

    finally:

        OBSERVATION_FILE.unlink(missing_ok=True)
