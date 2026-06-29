# test_move.py
from pydobot import Dobot
import time

device = Dobot(port='/dev/ttyACM1', verbose=False)

# Get starting position
pose = device.pose()
print(f"Starting position: X:{pose[0]:.1f} Y:{pose[1]:.1f} Z:{pose[2]:.1f}")

# Move to a known safe home position
print("\nMoving to home position...")
device.move_to(200, 0, 50, 0, wait=True)
print("Reached home")

# Small test movement
print("Moving to test point 1...")
device.move_to(200, 50, 50, 0, wait=True)
print("Reached test point 1")

print("Moving to test point 2...")
device.move_to(200, -50, 50, 0, wait=True)
print("Reached test point 2")

# Return home
print("Returning home...")
device.move_to(200, 0, 50, 0, wait=True)
print("Done")

device.close()
