# test_dobot.py
from pydobot import Dobot
import serial.tools.list_ports

# Connect to Dobot
device = Dobot(port='/dev/ttyACM1', verbose=True)

# Get current position
pose = device.pose()
print(f"\nCurrent position:")
print(f"  X: {pose[0]:.2f}mm")
print(f"  Y: {pose[1]:.2f}mm")
print(f"  Z: {pose[2]:.2f}mm")
print(f"  R: {pose[3]:.2f}°")

device.close()
