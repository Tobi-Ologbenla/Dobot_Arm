# capture_calibration_images.py
from picamera2 import Picamera2
import cv2
import numpy as np
import os

os.makedirs("calibration_images", exist_ok=True)

# ChArUco board parameters
SQUARES_X = 5
SQUARES_Y = 5
SQUARE_LENGTH = 0.020
MARKER_LENGTH = 0.015
ARUCO_DICT = cv2.aruco.DICT_4X4_50

aruco_dict = cv2.aruco.getPredefinedDictionary(ARUCO_DICT)
board = cv2.aruco.CharucoBoard(
    (SQUARES_X, SQUARES_Y),
    SQUARE_LENGTH,
    MARKER_LENGTH,
    aruco_dict
)
detector = cv2.aruco.CharucoDetector(board)

picam2 = Picamera2()
config = picam2.create_preview_configuration(main={"size": (1920, 1080), "format": "RGB888"})
picam2.configure(config)
picam2.start()

print("Press SPACE to capture, Q to quit")
print("Green corners = board detected. Aim for 20-30 images.")

count = 0
while True:
    frame = picam2.capture_array()

    # Ensure frame is valid BGR
    if frame is None or frame.size == 0:
        print("Empty frame, skipping")
        continue

    # Convert to BGR if needed
    if len(frame.shape) == 2:
        frame = cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)
    elif frame.shape[2] == 4:
        frame = cv2.cvtColor(frame, cv2.COLOR_RGBA2BGR)
    elif frame.shape[2] == 3:
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

    # Debug: print frame info occasionally
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    charuco_corners, charuco_ids, marker_corners, marker_ids = detector.detectBoard(gray)

    display = frame.copy()

    if charuco_ids is not None and len(charuco_ids) > 4:
        try:
            cv2.aruco.drawDetectedCornersCharuco(display, charuco_corners, charuco_ids, (0, 255, 0))
        except Exception as e:
            print(f"Draw error: {e}")
        status = f"DETECTED ({len(charuco_ids)} corners)"
        colour = (0, 255, 0)
    else:
        status = "NOT DETECTED"
        colour = (0, 0, 255)

    display_small = cv2.resize(display, (960, 540))
    cv2.putText(display_small, status, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, colour, 2)
    cv2.putText(display_small, f"Captured: {count}", (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.imshow("Calibration Capture", display_small)

    key = cv2.waitKey(1) & 0xFF
    if key == ord(' '):
        if charuco_ids is not None and len(charuco_ids) > 4:
            filename = f"calibration_images/calib_{count:03d}.jpg"
            cv2.imwrite(filename, frame)
            print(f"Saved {filename} — {len(charuco_ids)} corners detected")
            count += 1
        else:
            print("Board not detected — move it into view before capturing")
    elif key == ord('q'):
        break

picam2.stop()
cv2.destroyAllWindows()
print(f"Done — {count} images saved")
