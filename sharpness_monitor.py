# sharpness_monitor.py
from picamera2 import Picamera2
import cv2
import numpy as np

picam2 = Picamera2()
config = picam2.create_preview_configuration(main={"size": (1920, 1080), "format": "RGB888"})
picam2.configure(config)
picam2.start()

print("Adjust focus ring — aim for sharpness above 100")
print("Press Q to quit")

while True:
    frame = picam2.capture_array()
    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
    brightness = np.mean(gray)

    display = cv2.resize(frame, (960, 540))

    # Colour code the sharpness reading
    if sharpness > 100:
        colour = (0, 255, 0)    # green = good
    elif sharpness > 50:
        colour = (0, 165, 255)  # orange = marginal
    else:
        colour = (0, 0, 255)    # red = bad

    cv2.putText(display, f"Sharpness: {sharpness:.1f}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, colour, 2)
    cv2.putText(display, f"Brightness: {brightness:.1f}", (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

    # Show a zoomed crop of the centre for fine focus tuning
    h, w = gray.shape
    crop = frame[h//4:3*h//4, w//4:3*w//4]
    crop_display = cv2.resize(crop, (480, 270))
    cv2.imshow("Centre Crop (focus here)", crop_display)
    cv2.imshow("Live Sharpness Monitor", display)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

picam2.stop()
cv2.destroyAllWindows()
