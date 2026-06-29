from picamera2 import Picamera2, Preview
from picamera2.controls import Controls
import cv2
import numpy as np

picam2 = Picamera2()
config = picam2.create_preview_configuration(main={"size": (1920, 1080)})
picam2.configure(config)

# Start with auto exposure to get a baseline
picam2.set_controls({"AeEnable": True, "AwbEnable": True})
picam2.start()

print("Controls:")
print("  E/D — increase/decrease exposure time")
print("  G/F — increase/decrease gain (brightness)")
print("  A   — toggle auto exposure")
print("  S   — save current frame")
print("  Q   — quit")

auto_exp = True
exposure = 20000   # microseconds
gain = 1.0

while True:
    frame = picam2.capture_array()
    
    # Show histogram overlay so you can judge exposure
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
    display = cv2.resize(frame, (960, 540))
    
    mode = "AUTO" if auto_exp else f"EXP:{exposure} GAIN:{gain:.1f}"
    cv2.putText(display, mode, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    
    # Simple brightness indicator
    mean_brightness = np.mean(gray)
    cv2.putText(display, f"Brightness: {mean_brightness:.0f}/255", (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
    
    cv2.imshow("Camera Tuning", display)
    key = cv2.waitKey(100) & 0xFF

    if key == ord('q'):
        break
    elif key == ord('a'):
        auto_exp = not auto_exp
        picam2.set_controls({"AeEnable": auto_exp})
        print(f"Auto exposure: {auto_exp}")
    elif key == ord('e') and not auto_exp:
        exposure = min(exposure + 5000, 200000)
        picam2.set_controls({"ExposureTime": exposure})
    elif key == ord('d') and not auto_exp:
        exposure = max(exposure - 5000, 1000)
        picam2.set_controls({"ExposureTime": exposure})
    elif key == ord('g') and not auto_exp:
        gain = min(gain + 0.5, 8.0)
        picam2.set_controls({"AnalogueGain": gain})
    elif key == ord('f') and not auto_exp:
        gain = max(gain - 0.5, 1.0)
        picam2.set_controls({"AnalogueGain": gain})
    elif key == ord('s'):
        cv2.imwrite("tuned_frame.jpg", frame)
        print(f"Saved — exposure:{exposure} gain:{gain:.1f}")

picam2.stop()
cv2.destroyAllWindows()

# Print final values to copy into your main scripts
print(f"\nFinal settings:")
print(f"  ExposureTime: {exposure}")
print(f"  AnalogueGain: {gain}")
