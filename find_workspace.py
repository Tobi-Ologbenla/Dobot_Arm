# find_workspace.py
from pydobot import Dobot
import time

device = Dobot(port='/dev/ttyACM1', verbose=False)

pose = device.pose()
print(f"Current position: X:{pose[0]:.1f} Y:{pose[1]:.1f} Z:{pose[2]:.1f}")

print("\nEnter target coordinates to test (type 'q' to quit)")
print("Start with small movements from your current position")

while True:
    try:
        val = input("\nEnter X Y Z (e.g. 200 0 50): ")
        if val.lower() == 'q':
            break
        x, y, z = map(float, val.split())
        print(f"Moving to X:{x} Y:{y} Z:{z}...")
        device.move_to(x, y, z, 0, wait=True)
        pose = device.pose()
        print(f"Reached: X:{pose[0]:.1f} Y:{pose[1]:.1f} Z:{pose[2]:.1f}")
    except Exception as e:
        print(f"Failed: {e} — position likely out of range")

device.close()
