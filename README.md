# Vision vs Coordinate Control of a Robotic Arm

Experimental comparison of computer vision-based control against coordinate-based control on a Dobot Magician robotic arm using a Raspberry Pi. Developed as a final year capstone project for the BEng (Hons) Electrical and Electronic Engineering programme at the University of East London.

## Overview

This project implements two control strategies for a planar pick-and-place task and quantitatively compares their performance across 200 trials. The vision-based system uses OpenCV to detect a target object via HSV colour segmentation, converts its pixel position to robot coordinates using a planar homography, and commands the Dobot to perform a pick-and-place operation. The coordinate-based system serves as the baseline and uses predefined Cartesian coordinates without external sensing.

## Key Results

| Metric | Coordinate-Based | Vision-Based |
|--------|-----------------|--------------|
| Overall success rate | 74% | 58% |
| Standard deviation across runs | 9.2% | 28.2% |
| Minimum run success rate | 60% | 10% |
| Maximum run success rate | 90% | 100% |
| Detection failures | N/A | 0 |
| Primary failure mode | Insufficient Z depth | Positional error |

Coordinate-based control outperformed vision-based control by 16 percentage points overall and was approximately three times more consistent across independent runs. However, the vision system successfully detected the target object in every single trial, indicating that the performance limitation was in the coordinate transformation stage rather than the detection pipeline itself.

## Hardware

- **Robot:** Dobot Magician (4-DOF arm with pneumatic suction cup end-effector)
- **Computing:** Raspberry Pi 5
- **Camera:** Raspberry Pi HQ Camera with IMX477 sensor and CS-mount lens
- **Camera Mount:** Fixed tripod in eye-to-hand configuration at approximately 45 degrees

## Software Dependencies

```bash
sudo apt update
sudo apt install python3-pip python3-opencv python3-numpy
pip3 install opencv-contrib-python picamera2 pydobot numpy --break-system-packages
```

**Tested with:**
- Python 3.11+
- OpenCV 4.13+
- Raspberry Pi OS Bookworm

## Repository Structure
├── pick_and_place.py Vision-based pick and place (main deliverable)
├── coordinate_pick_and_place.py Coordinate-based baseline system
├── homography_calibration.py Pixel-to-robot coordinate calibration
├── calibrate_camera.py Intrinsic camera calibration
├── capture_calibration_images.py ChArUco board capture utility
├── tune_hsv.py HSV threshold tuning tool
├── analyse_results.py Statistical analysis of results
├── results/
│ ├── vision_results/ CSV logs from vision experiments
│ └── coordinate_results/ CSV logs from coordinate experiments
├── calibration/
│ ├── camera_calibration.pkl Intrinsic camera parameters
│ └── homography_calibration.pkl Homography transformation matrix
└── README.md
## Usage

### 1. Camera Calibration

Print a ChArUco board (5x5 grid, 20mm squares, 15mm markers, DICT_4X4) at 100% scale and mount it flat on a rigid surface.

```bash
python3 capture_calibration_images.py
python3 calibrate_camera.py
```

The camera calibration achieved a reprojection error of **1.97 pixels** in this study.

### 2. Homography Calibration

Ensure the Dobot is powered on and connected via USB. The script will move the robot to nine predefined positions across the workspace. At each position, click the tip of the end-effector in the live camera image and press SPACE.

```bash
python3 homography_calibration.py
```

The homography calibration achieved a mean error of **0.60mm** in this study.

### 3. Coordinate-Based Pick and Place

Place the target object at each of the ten predefined positions and follow the on-screen prompts.

```bash
python3 coordinate_pick_and_place.py
```

### 4. Vision-Based Pick and Place

Place the target object anywhere within the workspace. The system will detect it and execute a pick and place operation.

```bash
python3 pick_and_place.py
```

Controls:
- **SPACE** — Detect and execute pick and place
- **D** — Detect only (no movement)
- **Q** — Quit

### 5. Analyse Results

```bash
python3 analyse_results.py
```

## Methodology

The vision pipeline follows a look-and-move architecture:

1. **Capture** — Frame captured at 1920x1080 resolution from the HQ Camera
2. **Undistort** — Camera distortion corrected using intrinsic calibration parameters
3. **HSV Threshold** — Colour segmentation isolates the target object
4. **Morphology** — Opening and closing operations clean the binary mask
5. **Centroid** — Object centre computed using image moments
6. **Homography** — Pixel coordinates mapped to robot coordinates
7. **Robot Move** — Dobot commanded to pick position

Each control method was tested across 10 independent experimental runs of 10 trials, yielding 100 trials per method and 200 trials in total. Task success was determined by manual operator observation to avoid measurement bias from using the same camera for both control and evaluation.

## Limitations Identified

- Camera calibration reprojection error of 1.97 pixels exceeded the ideal threshold of 0.5 pixels, primarily due to print quality constraints on the calibration board
- HSV colour segmentation demonstrated sensitivity to ambient lighting variation
- Planar homography could not fully account for depth-dependent distortions introduced by the oblique camera angle
- Manual success recording introduced subjectivity into the results

## Future Work

- Reprint the calibration board at higher resolution and repeat calibration to achieve sub-0.5 pixel reprojection error
- Replace HSV colour segmentation with fiducial marker detection (ArUco) to eliminate lighting sensitivity
- Implement full hand-eye calibration to handle non-planar tasks and 3D object orientation
- Integrate an independent measurement system for automated ground truth verification
- Extend the experimental framework to include cycle time and static positioning accuracy metrics

## Academic Context

This project was submitted as the capstone project for the BEng (Hons) Electrical and Electronic Engineering programme at the University of East London in 2025/26. It addresses an identified gap in the literature regarding the quantitative comparison of vision-based and coordinate-based control on low-cost stepper-motor-driven platforms.

## Author

**Oluwatobi Ologbenla**  
BEng (Hons) Electrical and Electronic Engineering  
University of East London

Supervisor: Paola

## Acknowledgements

Development supported by the academic and technical staff of the School of Architecture, Computing and Engineering at the University of East London.

## License

This project is provided for educational and academic reference. If you use or adapt this work, please provide appropriate attribution.
