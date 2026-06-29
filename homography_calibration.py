# homography_calibration.py
from pydobot import Dobot
from picamera2 import Picamera2
import cv2
import numpy as np
import pickle
import time

picam2 = Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (1920, 1080), "format": "RGB888"}
)
picam2.configure(config)
picam2.start()
time.sleep(2)

device = Dobot(port='/dev/ttyACM0', verbose=False)

# Grid of known robot positions across the workspace
SAFE_Z = -30
positions = [
    (185, -40, SAFE_Z, 0),
    (255, -35, SAFE_Z, 0),
    (175,  40, SAFE_Z, 0),
    (245,  45, SAFE_Z, 0),
    (215,  10, SAFE_Z, 0),
    (170, -10, SAFE_Z, 0),
    (260,  20, SAFE_Z, 0),
    (200,  50, SAFE_Z, 0),
    (230, -20, SAFE_Z, 0),
]

print("Homography calibration")
print("At each position, click on the TIP of the robot end effector in the image")
print("Press ENTER to start...")
input()

robot_points = []
image_points = []
click_point = None

def mouse_callback(event, x, y, flags, param):
    global click_point
    if event == cv2.EVENT_LBUTTONDOWN:
        click_point = (x * 2, y * 2)  # scale back to full resolution
        print(f"  Clicked pixel: {click_point}")

cv2.namedWindow("Click end effector tip")
cv2.setMouseCallback("Click end effector tip", mouse_callback)

for i, (x, y, z, r) in enumerate(positions):
    print(f"\nMoving to position {i+1}/{len(positions)}: X:{x} Y:{y}")
    device.move_to(x, y, z, r, wait=True)
    time.sleep(1)

    click_point = None
    print("  Click the tip of the end effector in the image, then press SPACE")

    while True:
        frame = picam2.capture_array()
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        display = cv2.resize(frame, (960, 540))

        if click_point is not None:
            # Draw marker at clicked point (scaled to display)
            dx = click_point[0] // 2
            dy = click_point[1] // 2
            cv2.drawMarker(display, (dx, dy), (0, 255, 0),
                          cv2.MARKER_CROSS, 20, 2)

        cv2.putText(display, f"Position {i+1}/{len(positions)} — click tip then SPACE",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(display, f"Robot: X:{x} Y:{y}", (10, 60),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.imshow("Click end effector tip", display)

        key = cv2.waitKey(1) & 0xFF
        if key == ord(' ') and click_point is not None:
            robot_points.append([x, y])
            image_points.append(list(click_point))
            print(f"  Recorded — robot:({x},{y}) pixel:({click_point})")
            break
        elif key == ord('q'):
            break

cv2.destroyAllWindows()

print(f"\n{len(robot_points)} point pairs collected")

if len(robot_points) < 4:
    print("Need at least 4 points. Exiting.")
    device.close()
    picam2.stop()
    exit()

# Calculate homography
src = np.array(image_points, dtype=np.float32)
dst = np.array(robot_points, dtype=np.float32)

H, mask = cv2.findHomography(src, dst, cv2.RANSAC)

print(f"\nHomography matrix:\n{H}")

# Test accuracy on the calibration points
print("\nCalibration accuracy check:")
total_error = 0
for i, (img_pt, robot_pt) in enumerate(zip(image_points, robot_points)):
    pt = np.array([[[img_pt[0], img_pt[1]]]], dtype=np.float32)
    predicted = cv2.perspectiveTransform(pt, H)[0][0]
    error = np.sqrt((predicted[0] - robot_pt[0])**2 + (predicted[1] - robot_pt[1])**2)
    total_error += error
    print(f"  Point {i+1}: predicted({predicted[0]:.1f},{predicted[1]:.1f}) "
          f"actual({robot_pt[0]},{robot_pt[1]}) error:{error:.2f}mm")

print(f"\nMean error: {total_error/len(robot_points):.2f}mm")

# Save
with open("homography_calibration.pkl", "wb") as f:
    pickle.dump({"H": H, "image_points": image_points, "robot_points": robot_points}, f)

print("Saved to homography_calibration.pkl")

device.move_to(215, 10, SAFE_Z, 0, wait=True)
device.close()
picam2.stop()
