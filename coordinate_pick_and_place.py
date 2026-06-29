# coordinate_pick_and_place.py
from pydobot import Dobot
import time
import csv
import os

# ── Robot ─────────────────────────────────────────────────────────────────────
device = Dobot(port='/dev/ttyACM1', verbose=False)

SAFE_Z  =  20   # safe travel height
PICK_Z  = -46   # height to pick up cube — adjust to match your setup
DROP_X  = 150
DROP_Y  =  0

# ── Predefined pick positions ─────────────────────────────────────────────────
# These are the fixed coordinates the robot will move to
# Spread across your workspace — adjust to match where you'll place the cube
PICK_POSITIONS = [
    (185, -50,-46),
    (245, -57,-50),
    #(165,  -17,-45), replaced due to being out of range
    (220,  -30,-47),
    (274,  -27,-50),
    (194,  -4,-47),
    (249, 0, -50),
    (170,  26, -47),
    (280,  23, -50),
    (194, 55,-47),
    (254,  52,-51),
]

# ── CSV Logging ───────────────────────────────────────────────────────────────
LOG_FILE = "final_coordinate_results.csv"
if not os.path.exists(LOG_FILE):
    with open(LOG_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "trial", "target_x", "target_y",
            "actual_x", "actual_y",
            "success", "notes"
        ])

def log_result(trial, tx, ty, ax, ay, success, notes=""):
    with open(LOG_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([trial, tx, ty, ax, ay, success, notes])

# ── Pick and place function ───────────────────────────────────────────────────
def pick_and_place(tx, ty,tz, trial):
    print(f"\n[Trial {trial}] Moving to X:{tx} Y:{ty}")

    try:
        # Move above pick position
        device.move_to(tx, ty, SAFE_Z, 0, wait=True)
        time.sleep(0.5)

        # Lower to pick height
        device.move_to(tx, ty, tz, 0, wait=True)
        time.sleep(0.3)

        # Activate suction
        device.suck(True)
        time.sleep(0.5)

        # Lift up
        device.move_to(tx, ty, SAFE_Z, 0, wait=True)
        time.sleep(0.3)

        # Move to drop position
        device.move_to(DROP_X, DROP_Y, SAFE_Z, 0, wait=True)
        time.sleep(0.3)

        # Lower to drop
        device.move_to(DROP_X, DROP_Y, PICK_Z, 0, wait=True)
        time.sleep(0.3)

        # Release suction
        device.suck(False)
        time.sleep(0.5)

        # Return to safe height
        device.move_to(DROP_X, DROP_Y, SAFE_Z, 0, wait=True)

        # Read actual position
        pose = device.pose()
        ax, ay = pose[0], pose[1]

        print(f"[Trial {trial}] Complete — actual drop: X:{ax:.1f} Y:{ay:.1f}")
        return True, ax, ay

    except Exception as e:
        print(f"[Trial {trial}] Failed: {e}")
        device.suck(False)
        device.move_to(215, 10, SAFE_Z, 0, wait=True)
        return False, tx, ty

# ── Main ──────────────────────────────────────────────────────────────────────
print("=" * 50)
print("Coordinate-based Pick and Place")
print("=" * 50)
print(f"{len(PICK_POSITIONS)} positions defined")
print("Commands:")
print("  ENTER — execute next pick and place")
print("  S     — skip current position")
print("  R     — retry current position")
print("  Q     — quit")
print("=" * 50)

# Move to home
device.move_to(215, 10, SAFE_Z, 0, wait=True)

trial = 1
pos_index = 0

while pos_index < len(PICK_POSITIONS):
    tx, ty,tz = PICK_POSITIONS[pos_index]

    print(f"\nReady for trial {trial}")
    print(f"Place cube at X:{tx} Y:{ty}")
    print("ENTER=go  S=skip  R=retry  Q=quit")

    cmd = input("> ").strip().lower()

    if cmd == 'q':
        break

    elif cmd == 's':
        print(f"Skipping position {pos_index + 1}")
        log_result(trial, tx, ty, tx, ty, False, "skipped")
        pos_index += 1
        trial += 1

    elif cmd in ('', 'r'):
        success, ax, ay = pick_and_place(tx, ty,tz, trial)
        
        if success:
            print(f"Success? (y/n): ", end="")
            outcome = input().strip().lower()
            actually_succeeded = outcome == 'y'
        else:
            actually_succeeded = False

        log_result(trial, tx, ty, ax, ay, actually_succeeded)

        if cmd != 'r':
            pos_index += 1
        trial += 1

# ── Cleanup ───────────────────────────────────────────────────────────────────
device.suck(False)
device.move_to(215, 10, SAFE_Z, 0, wait=True)
device.close()
print(f"\nDone — results saved to {LOG_FILE}")
