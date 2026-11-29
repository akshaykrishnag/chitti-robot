
import cv2
import numpy as np
import supervision as sv

import hailo_detection_ros as detector

# =====================================
# TRACKING CONFIGURATION
# =====================================

tracker = sv.ByteTrack(
    track_activation_threshold=0.40,
    lost_track_buffer=30,
    minimum_matching_threshold=0.80,
    frame_rate=20,
    minimum_consecutive_frames=2
)

# Allow lower confidence detections
# to assist ByteTrack association.

detector.CONFIDENCE = 0.20

# Preserve the existing detection decoder.

original_draw = detector.draw_detections


# =====================================
# OBJECT TRACKING
# =====================================

def draw_tracked_objects(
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

    # Extract detections using our existing
    # working Hailo postprocessing function.

    objects = original_draw(
        frame.copy(),
        detections,
        input_width,
        input_height,
        scale_x,
        scale_y,
        pad_x,
        pad_y
    )

    if objects:

        tracking_input = sv.Detections(

            xyxy=np.array(
                [obj["bbox"] for obj in objects],
                dtype=np.float32
            ),

            confidence=np.array(
                [obj["confidence"] for obj in objects],
                dtype=np.float32
            ),

            class_id=np.array(
                [obj["class_id"] for obj in objects],
                dtype=int
            )

        )

    else:

        tracking_input = sv.Detections.empty()

    # Update ByteTrack every processed frame.

    tracked = tracker.update_with_detections(
        tracking_input
    )

    tracked_objects = []

    if tracked.tracker_id is None:
        return tracked_objects

    for i in range(len(tracked)):

        track_id = int(tracked.tracker_id[i])

        class_id = int(tracked.class_id[i])

        confidence = float(tracked.confidence[i])

        x1, y1, x2, y2 = map(
            int, tracked.xyxy[i]
        )

        label = detector.LABELS[class_id]

        center_x = (x1 + x2) / (2 * width)

        center_y = (y1 + y2) / (2 * height)

        if center_x < 0.33:
            position = "left"

        elif center_x > 0.67:
            position = "right"

        else:
            position = "center"

        color = (
            (track_id * 67) % 200 + 55,
            (track_id * 97) % 200 + 55,
            (track_id * 37) % 200 + 55
        )

        cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            color,
            2
        )

        cv2.putText(
            frame,
            f"ID:{track_id} {label} {confidence:.2f}",
            (x1, max(18, y1 - 7)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            color,
            2
        )

        cv2.circle(
            frame,
            (
                int((x1 + x2) / 2),
                int((y1 + y2) / 2)
            ),
            4,
            color,
            -1
        )

        tracked_objects.append({

            "track_id": track_id,

            "class_id": class_id,

            "object": label,

            "confidence": round(confidence, 3),

            "bbox": [x1, y1, x2, y2],

            "center_x": round(center_x, 3),

            "center_y": round(center_y, 3),

            "position": position

        })

    return tracked_objects


# =====================================
# START EXISTING HAILO PIPELINE
# =====================================

if __name__ == "__main__":

    print("CHITTI - ByteTrack Enabled")

    print("Detection: Hailo-8 NPU")

    print("Tracking: Raspberry Pi CPU")

    detector.draw_detections = draw_tracked_objects

    detector.main()
