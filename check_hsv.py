# check_hsv.py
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

def mouse_callback(event, x, y, flags, param):
    if event == cv2.EVENT_LBUTTONDOWN:
        # Scale click back to full resolution
        fx, fy = x * 2, y * 2
        hsv = param
        h = hsv[fy, fx, 0]
        s = hsv[fy, fx, 1]
        v = hsv[fy, fx, 2]
        print(f"Clicked pixel ({fx},{fy}) -> HSV: H:{h} S:{s} V:{v}")

cv2.namedWindow("Click on cube")

while True:
    frame = picam2.capture_array()
    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    display = cv2.resize(frame, (960, 540))
    cv2.setMouseCallback("Click on cube", mouse_callback, hsv)
    cv2.putText(display, "Click on the cube to get HSV values",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
    cv2.imshow("Click on cube", display)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

picam2.stop()
cv2.destroyAllWindows()
