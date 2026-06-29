# hand_eye_calibration.py
from pydobot import Dobot
from picamera2 import Picamera2
import cv2
import numpy as np
import pickle
import time

# Load camera calibration
with open("camera_calibration.pkl", "rb") as f:
    calib = pickle.load(f)
camera_matrix = calib["camera_matrix"]
dist_coeffs = calib["dist_coeffs"]

# ChArUco board setup
SQUARES_X = 5
SQUARES_Y = 5
SQUARE_LENGTH = 0.020
MARKER_LENGTH = 0.015
ARUCO_DICT = cv2.aruco.DICT_4X4_50

aruco_dict = cv2.aruco.getPredefinedDictionary(ARUCO_DICT)
board = cv2.aruco.CharucoBoard(
    (SQUARES_X, SQUARES_Y),
    SQUARE_LENGTH,
    MARKER_LENGTH,
    aruco_dict
)
charuco_detector = cv2.aruco.CharucoDetector(board)

# Camera setup
picam2 = Picamera2()
config = picam2.create_preview_configuration(
    main={"size": (1920, 1080), "format": "RGB888"}
)
picam2.configure(config)
picam2.start()
time.sleep(2)

# Dobot setup
device = Dobot(port='/dev/ttyACM0', verbose=False)

# Varied positions with rotations across the workspace
SAFE_Z = -40
positions = [
    # Centre positions with different rotations
    (215, 10, SAFE_Z,  0),
    (215, 10, SAFE_Z,  30),
    (215, 10, SAFE_Z, -30),
    (215, 10, SAFE_Z,  60),
    (215, 10, SAFE_Z, -60),

    # Different XY positions with rotation
    (185, -40, SAFE_Z,  20),
    (255, -35, SAFE_Z, -20),
    (175,  40, SAFE_Z,  40),
    (245,  45, SAFE_Z, -40),

    # Extra varied positions
    (170, -10, SAFE_Z,  15),
    (260,  20, SAFE_Z, -15),
    (200,  50, SAFE_Z,  25),
]

print(f"Will visit {len(positions)} positions")
print("Place the ChArUco board flat in the centre of the workspace")
print("Press ENTER to start...")
input()

robot_poses = []
camera_poses = []

for i, (x, y, z, r) in enumerate(positions):
    print(f"\nMoving to position {i+1}/{len(positions)}: X:{x} Y:{y} Z:{z} R:{r}")
    try:
        device.move_to(x, y, z, r, wait=True)
    except Exception as e:
        print(f"  Move failed: {e} — skipping")
        continue
    time.sleep(1)

    # Capture and detect
    frame = picam2.capture_array()
    frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    charuco_corners, charuco_ids, _, _ = charuco_detector.detectBoard(gray)

    if charuco_ids is not None and len(charuco_ids) >= 4:
        ret, rvec, tvec = cv2.solvePnP(
            board.getChessboardCorners()[charuco_ids.flatten()],
            charuco_corners,
            camera_matrix,
            dist_coeffs
        )

        if ret:
            R_cam, _ = cv2.Rodrigues(rvec)
            t_cam = tvec.flatten()

            T_cam = np.eye(4)
            T_cam[:3, :3] = R_cam
            T_cam[:3, 3] = t_cam

            # Get robot pose
            pose = device.pose()
            angle_r = np.radians(pose[3])
            R_robot = np.array([
                [np.cos(angle_r), -np.sin(angle_r), 0],
                [np.sin(angle_r),  np.cos(angle_r), 0],
                [0,                0,                1]
            ])
            T_robot = np.eye(4)
            T_robot[:3, :3] = R_robot
            T_robot[0, 3] = pose[0] / 1000
            T_robot[1, 3] = pose[1] / 1000
            T_robot[2, 3] = pose[2] / 1000

            robot_poses.append(T_robot)
            camera_poses.append(T_cam)

            # Draw detections
            cv2.aruco.drawDetectedCornersCharuco(frame, charuco_corners, charuco_ids)
            cv2.drawFrameAxes(frame, camera_matrix, dist_coeffs, rvec, tvec, 0.03)
            display = cv2.resize(frame, (960, 540))
            cv2.putText(display, f"Pos {i+1} — DETECTED ({len(charuco_ids)} corners)", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.imshow("Hand-Eye Calibration", display)
            cv2.waitKey(500)
            print(f"  Detected {len(charuco_ids)} corners — t: {t_cam.round(4)}")
    else:
        display = cv2.resize(frame, (960, 540))
        cv2.putText(display, f"Pos {i+1} — NOT DETECTED", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.imshow("Hand-Eye Calibration", display)
        cv2.waitKey(500)
        print(f"  Board not detected at this position")

cv2.destroyAllWindows()

print(f"\n{len(robot_poses)} valid positions collected")

if len(robot_poses) < 4:
    print("Not enough valid positions — need at least 4. Check board visibility and retry.")
    device.close()
    picam2.stop()
    exit()

print("Running hand-eye calibration...")

R_robot_list = [T[:3, :3] for T in robot_poses]
t_robot_list = [T[:3, 3] for T in robot_poses]
R_cam_list   = [T[:3, :3] for T in camera_poses]
t_cam_list   = [T[:3, 3] for T in camera_poses]

R_hand_eye, t_hand_eye = cv2.calibrateHandEye(
    R_robot_list, t_robot_list,
    R_cam_list,   t_cam_list,
    method=cv2.CALIB_HAND_EYE_PARK
)

print(f"\nHand-eye rotation matrix:\n{R_hand_eye}")
print(f"\nHand-eye translation vector:\n{t_hand_eye}")

with open("hand_eye_calibration.pkl", "wb") as f:
    pickle.dump({
        "R_hand_eye": R_hand_eye,
        "t_hand_eye": t_hand_eye
    }, f)

print("\nSaved to hand_eye_calibration.pkl")

device.move_to(215, 10, SAFE_Z, 0, wait=True)
device.close()
picam2.stop()
