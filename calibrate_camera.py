# calibrate_camera.py
import cv2
import numpy as np
import glob
import pickle

# ChArUco board parameters — must match your printed board
SQUARES_X = 5
SQUARES_Y = 5
SQUARE_LENGTH = 0.020   # 20mm in metres
MARKER_LENGTH = 0.015   # 15mm in metres
ARUCO_DICT = cv2.aruco.DICT_4X4_50

aruco_dict = cv2.aruco.getPredefinedDictionary(ARUCO_DICT)
board = cv2.aruco.CharucoBoard(
    (SQUARES_X, SQUARES_Y),
    SQUARE_LENGTH,
    MARKER_LENGTH,
    aruco_dict
)
detector = cv2.aruco.CharucoDetector(board)

all_charuco_corners = []
all_charuco_ids = []
image_size = None

images = glob.glob("calibration_images/*.jpg")
print(f"Found {len(images)} calibration images\n")

for fname in images:
    img = cv2.imread(fname)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    image_size = gray.shape[::-1]

    charuco_corners, charuco_ids, _, _ = detector.detectBoard(gray)

    if charuco_ids is not None and len(charuco_ids) > 4:
        all_charuco_corners.append(charuco_corners)
        all_charuco_ids.append(charuco_ids)
        print(f"  ✓ {fname} — {len(charuco_ids)} corners")
    else:
        print(f"  ✗ {fname} — not enough corners detected, skipping")

print(f"\nCalibrating using {len(all_charuco_corners)} valid images...")

ret, camera_matrix, dist_coeffs, rvecs, tvecs = cv2.aruco.calibrateCameraCharuco(
    all_charuco_corners,
    all_charuco_ids,
    board,
    image_size,
    None,
    None
)

print(f"\nReprojection error: {ret:.4f} px  (aim for < 0.5)")
print(f"\nCamera matrix:\n{camera_matrix}")
print(f"\nDistortion coefficients:\n{dist_coeffs}")

with open("camera_calibration.pkl", "wb") as f:
    pickle.dump({
        "camera_matrix": camera_matrix,
        "dist_coeffs": dist_coeffs,
        "reprojection_error": ret
    }, f)

print("\nCalibration saved to camera_calibration.pkl")
