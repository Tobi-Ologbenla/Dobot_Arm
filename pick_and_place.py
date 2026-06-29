# pick_and_place.py
from picamera2 import Picamera2
from pydobot import Dobot
import cv2
import numpy as np
import pickle
import time
import csv
import os

# ── Calibration ──────────────────────────────────────────────────────────────
with open("camera_calibration.pkl", "rb") as f:
    calib = pickle.load(f)
camera_matrix = calib["camera_matrix"]
dist_coeffs   = calib["dist_coeffs"]

with open("homography_calibration.pkl", "rb") as f:
    hom = pickle.load(f)
H = hom["H"]

# ── Camera ────────────────────────────────────────────────────────────────────
picam2 = Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (1920, 1080), "format": "RGB888"}
)
picam2.configure(config)
picam2.start()
time.sleep(2)

# ── Robot ─────────────────────────────────────────────────────────────────────
device = Dobot(port='/dev/ttyACM0', verbose=False)
SAFE_Z    = 20    # safe travel height
PICK_Z    = -47   # height to pick up cube
DROP_X    = 190   # drop position
DROP_Y    = 0
DROP_Z = -40
SPEED     = 100

# ── HSV Detection ─────────────────────────────────────────────────────────────
LOWER_CUBE = np.array([100,  80,  40])
UPPER_CUBE = np.array([135, 255, 255])
MIN_AREA   = 1000

# ── CSV Logging ───────────────────────────────────────────────────────────────
LOG_FILE = "vision_results.csv"
if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "trial", "detected_x", "detected_y",
            "target_x", "target_y", "success", "notes"
        ])

def log_result(trial, rx, ry, tx, ty, success, notes=""):
    with open(LOG_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([trial, rx, ry, tx, ty, success, notes])

# ── Detection function ────────────────────────────────────────────────────────
def detect_cube(frame):
    """Returns (cx, cy, rx, ry, display_frame) or None if not detected."""
    undistorted = cv2.undistort(frame, camera_matrix, dist_coeffs)
    hsv  = cv2.cvtColor(undistorted, cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, LOWER_CUBE, UPPER_CUBE)

    kernel_open  = np.ones((3,  3),  np.uint8)
    kernel_close = np.ones((40, 40), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel_open)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel_close)

    contours, _ = cv2.findContours(
        mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )

    display = cv2.resize(undistorted, (960, 540))

    # Show mask in corner
    mask_small = cv2.resize(mask, (240, 135))
    display[0:135, 0:240] = cv2.cvtColor(mask_small, cv2.COLOR_GRAY2BGR)
    cv2.putText(display, "mask", (5, 150),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    if not contours:
        return None, display

    largest = max(contours, key=cv2.contourArea)
    area    = cv2.contourArea(largest)

    if area < MIN_AREA:
        return None, display

    # Centroid
    M = cv2.moments(largest)
    if M["m00"] == 0:
        return None, display

    cx = int(M["m10"] / M["m00"])
    cy = int(M["m01"] / M["m00"])

    # Bounding box for drawing only
    bx, by, bw, bh = cv2.boundingRect(largest)

    # Convert centroid to robot coordinates
    pt          = np.array([[[float(cx), float(cy)]]], dtype=np.float32)
    robot_coord = cv2.perspectiveTransform(pt, H)[0][0]
    rx, ry      = float(robot_coord[0]), float(robot_coord[1])

    # Draw
    dx, dy = cx // 2, cy // 2
    cv2.rectangle(display,
                  (bx // 2, by // 2),
                  ((bx + bw) // 2, (by + bh) // 2),
                  (0, 255, 0), 2)
    cv2.drawMarker(display, (dx, dy),
                   (0, 255, 0), cv2.MARKER_CROSS, 20, 2)
    cv2.putText(display,
                f"X:{rx:.1f} Y:{ry:.1f} area:{area:.0f}",
                (bx // 2, by // 2 - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

    return (cx, cy, rx, ry), display

# ── Pick and place function ───────────────────────────────────────────────────
def pick_and_place(rx, ry, trial):
    print(f"\n[Trial {trial}] Moving to X:{rx:.1f} Y:{ry:.1f}")

    # Move above cube
    Y_OFFSET = 0  # correction for systematic homography error
    X_OFFSET = -15
    device.move_to(rx + X_OFFSET, ry + Y_OFFSET, SAFE_Z, 0, wait=True)
    time.sleep(0.5)

    # Lower to pick height
    device.move_to(rx+ X_OFFSET, ry + Y_OFFSET, PICK_Z, 0, wait=True)
    time.sleep(0.3)

    # Activate suction
    device.suck(True)
    time.sleep(0.5)

    # Lift up
    device.move_to(rx+X_OFFSET, ry+Y_OFFSET, SAFE_Z, 0, wait=True)
    time.sleep(0.3)

    # Move to drop position
    device.move_to(DROP_X, DROP_Y, SAFE_Z, 0, wait=True)
    time.sleep(0.3)

    # Lower to drop
    device.move_to(DROP_X, DROP_Y, DROP_Z, 0, wait=True)
    time.sleep(0.3)

    # Release suction
    device.suck(False)
    time.sleep(0.5)

    # Return to safe height
    device.move_to(DROP_X, DROP_Y, SAFE_Z, 0, wait=True)

    print(f"[Trial {trial}] Complete")

# ── Main loop ─────────────────────────────────────────────────────────────────
print("=" * 50)
print("Vision-based Pick and Place")
print("=" * 50)
print("Commands:")
print("  SPACE — detect cube and execute pick and place")
print("  D     — detect only (no movement)")
print("  Q     — quit")
print(f"Results logged to {LOG_FILE}")
print("=" * 50)

trial = 1

# Move to home position
device.move_to(215, 10, SAFE_Z, 0, wait=True)

while True:
    frame = picam2.capture_array()
    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)

    result, display = detect_cube(frame)

    if result:
        cx, cy, rx, ry = result
        cv2.putText(display,
                    "SPACE=pick  D=detect only  Q=quit",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
    else:
        cv2.putText(display, "No cube detected", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.putText(display,
                    "SPACE=pick  D=detect only  Q=quit",
                    (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

    cv2.putText(display, f"Trial: {trial}", (800, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.imshow("Pick and Place", display)

    key = cv2.waitKey(1) & 0xFF

    if key == ord('q'):
        break

    elif key == ord(' '):
        if result:
            cx, cy, rx, ry = result
            try:
                pick_and_place(rx, ry, trial)
                # Ask for manual success confirmation
                cv2.destroyAllWindows()
                outcome = input(f"Trial {trial} — did the robot successfully pick the cube? (y/n): ").strip().lower()
                success = outcome == 'y'
                log_result(trial, rx, ry, rx, ry, success)
                print(f"Trial {trial} logged as {'SUCCESS' if success else 'FAIL'}")
                if not success:
                    notes = input("Brief reason for failure (detection/position/suction/other): ").strip()
                    log_result(trial, rx, ry, rx, ry, success, notes)
                else:
                    log_result(trial, rx, ry, rx, ry, success)
                trial += 1
            except Exception as e:
                print(f"Pick and place failed: {e}")
                log_result(trial, rx, ry, rx, ry, False, str(e))
                device.suck(False)
                device.move_to(215, 10, SAFE_Z, 0, wait=True)
                trial += 1
        else:
            print("No cube detected — place cube in workspace first")
# ── Cleanup ───────────────────────────────────────────────────────────────────
device.suck(False)
device.move_to(215, 10, SAFE_Z, 0, wait=True)
device.close()
picam2.stop()
cv2.destroyAllWindows()
print(f"\nDone — results saved to {LOG_FILE}")
