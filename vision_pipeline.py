# vision_pipeline.py
from picamera2 import Picamera2
import cv2
import numpy as np
import pickle
import time

# Load calibrations
with open("camera_calibration.pkl", "rb") as f:
    calib = pickle.load(f)
camera_matrix = calib["camera_matrix"]
dist_coeffs = calib["dist_coeffs"]

with open("homography_calibration.pkl", "rb") as f:
    hom = pickle.load(f)
H = hom["H"]

picam2 = Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (1920, 1080), "format": "RGB888"}
)
picam2.configure(config)
picam2.start()
time.sleep(2)

# Red HSV range — we'll tune these values next
LOWER_RED1 = np.array([100, 80, 40])
UPPER_RED1 = np.array([135, 255, 255])
LOWER_RED2 = np.array([115, 170, 50])  # same, no wraparound needed
UPPER_RED2 = np.array([128, 225, 190])

# Minimum contour area to filter out noise (pixels)
MIN_AREA = 500

print("Vision pipeline running")
print("Place red cube in workspace")
print("Press Q to quit")

while True:
    frame = picam2.capture_array()
    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

    # Undistort using camera calibration
    frame = cv2.undistort(frame, camera_matrix, dist_coeffs)

    # Convert to HSV for colour detection
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Red wraps around in HSV so we need two masks
    mask1 = cv2.inRange(hsv, LOWER_RED1, UPPER_RED1)
    mask2 = cv2.inRange(hsv, LOWER_RED2, UPPER_RED2)
    mask = cv2.bitwise_or(mask1, mask2)

    # Clean up mask with morphological operations
    kernel_open  = np.ones((3, 3), np.uint8)
    kernel_close = np.ones((40, 40), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel_open)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel_close)

    # Find contours
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)

    display = cv2.resize(frame, (960, 540))
    cv2.imshow("Full Mask", cv2.resize(mask, (960, 540)))
    detected = False

    if contours:
        # Take the largest contour
        largest = max(contours, key=cv2.contourArea)
        # After "largest = max(contours, key=cv2.contourArea)"
        x, y, w, h = cv2.boundingRect(largest)
        M = cv2.moments(largest)
        cx = int(M["m10"] / M["m00"])
        cy = int(M["m01"] / M["m00"])
        print(f"Bounding box: x:{x} y:{y} w:{w} h:{h}")
        print(f"Centroid: cx:{cx} cy:{cy}")
        print(f"Bounding box centre: {x+w//2} {y+h//2}")
        area = cv2.contourArea(largest)

        if area > MIN_AREA:
            # Get bounding box and centre
            # Use contour centroid for more accurate centre
            M = cv2.moments(largest)
            if M["m00"] != 0:
                cx = int(M["m10"] / M["m00"])
                cy = int(M["m01"] / M["m00"])
            else:
                x, y, w, h = cv2.boundingRect(largest)
                cx = x + w // 2
                cy = y + h // 2

            # Still get bounding box for drawing
            x, y, w, h = cv2.boundingRect(largest)

            # Convert to robot coordinates
            pt = np.array([[[float(cx), float(cy)]]], dtype=np.float32)
            robot_coords = cv2.perspectiveTransform(pt, H)[0][0]
            rx, ry = robot_coords[0], robot_coords[1]

            # Draw on display
            dx = int(cx * 0.5)
            dy = int(cy * 0.5)
            dw = int(w  * 0.5)
            dh = int(h  * 0.5)
            cv2.rectangle(display, (dx, dy), (dx + dw, dy + dh),
                          (0, 255, 0), 2)
            cv2.drawMarker(display, (dx + dw//2, dy + dh//2),
                          (0, 255, 0), cv2.MARKER_CROSS, 20, 2)
            cv2.putText(display,
                        f"X:{rx:.1f} Y:{ry:.1f} area:{area:.0f}",
                        (dx, dy - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

            print(f"Red cube: pixel({cx},{cy}) -> robot({rx:.1f},{ry:.1f})")
            detected = True

    if not detected:
        cv2.putText(display, "No red object detected", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

    # Show mask in corner for debugging
    mask_small = cv2.resize(mask, (240, 135))
    mask_bgr = cv2.cvtColor(mask_small, cv2.COLOR_GRAY2BGR)
    display[0:135, 0:240] = mask_bgr
    cv2.putText(display, "mask", (5, 150),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    cv2.imshow("Vision Pipeline", display)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

picam2.stop()
cv2.destroyAllWindows()
