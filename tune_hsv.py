# tune_hsv.py
from picamera2 import Picamera2
import cv2
import numpy as np
import time

picam2 = Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (1920, 1080), "format": "RGB888"}
)
picam2.configure(config)
picam2.start()
time.sleep(2)

def nothing(x):
    pass

cv2.namedWindow("HSV Tuner")
cv2.createTrackbar("H Low",  "HSV Tuner", 0,   179, nothing)
cv2.createTrackbar("H High", "HSV Tuner", 179, 179, nothing)
cv2.createTrackbar("S Low",  "HSV Tuner", 0,   255, nothing)
cv2.createTrackbar("S High", "HSV Tuner", 255, 255, nothing)
cv2.createTrackbar("V Low",  "HSV Tuner", 0,   255, nothing)
cv2.createTrackbar("V High", "HSV Tuner", 255, 255, nothing)

print("Adjust sliders until only the cube appears white in the mask")
print("Press S to save values, Q to quit")

while True:
    frame = picam2.capture_array()
    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    hl = cv2.getTrackbarPos("H Low",  "HSV Tuner")
    hh = cv2.getTrackbarPos("H High", "HSV Tuner")
    sl = cv2.getTrackbarPos("S Low",  "HSV Tuner")
    sh = cv2.getTrackbarPos("S High", "HSV Tuner")
    vl = cv2.getTrackbarPos("V Low",  "HSV Tuner")
    vh = cv2.getTrackbarPos("V High", "HSV Tuner")

    lower = np.array([hl, sl, vl])
    upper = np.array([hh, sh, vh])
    mask = cv2.inRange(hsv, lower, upper)

    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN,  kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    display = cv2.resize(frame, (960, 540))
    mask_display = cv2.resize(mask, (960, 540))
    mask_bgr = cv2.cvtColor(mask_display, cv2.COLOR_GRAY2BGR)

    # Show values on screen
    cv2.putText(display,
                f"H:{hl}-{hh} S:{sl}-{sh} V:{vl}-{vh}",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

    cv2.imshow("HSV Tuner", display)
    cv2.imshow("Mask", mask_bgr)

    key = cv2.waitKey(1) & 0xFF
    if key == ord('s'):
        print(f"\nSaved HSV values:")
        print(f"LOWER = np.array([{hl}, {sl}, {vl}])")
        print(f"UPPER = np.array([{hh}, {sh}, {vh}])")
    elif key == ord('q'):
        break

picam2.stop()
cv2.destroyAllW
