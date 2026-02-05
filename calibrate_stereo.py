#!/usr/bin/env python3
"""
Stereo Camera Calibration Script for OV9732 Cameras
This script helps calibrate stereo cameras using checkerboard pattern
"""

import cv2
import numpy as np
import glob
import os
import argparse
import yaml


def capture_calibration_images(left_id, right_id, output_dir='calibration_images', 
                               pattern_size=(9, 6)):
    """Capture calibration images from both cameras"""
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'left'), exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'right'), exist_ok=True)
    
    # Open cameras
    cap_left = cv2.VideoCapture(left_id)
    cap_right = cv2.VideoCapture(right_id)
    
    if not cap_left.isOpened() or not cap_right.isOpened():
        print("Error: Cannot open cameras")
        return
    
    print("\n" + "="*50)
    print("Stereo Camera Calibration - Image Capture")
    print("="*50)
    print(f"Pattern size: {pattern_size[0]}x{pattern_size[1]}")
    print("\nInstructions:")
    print("- Position checkerboard in view of both cameras")
    print("- Press SPACE to capture image")
    print("- Press 'q' to quit")
    print("- Capture 20-30 images from different angles/positions")
    print("="*50 + "\n")
    
    img_count = 0
    
    while True:
        # Read frames
        ret_left, frame_left = cap_left.read()
        ret_right, frame_right = cap_right.read()
        
        if not ret_left or not ret_right:
            print("Error reading frames")
            break
        
        # Convert to grayscale for corner detection
        gray_left = cv2.cvtColor(frame_left, cv2.COLOR_BGR2GRAY)
        gray_right = cv2.cvtColor(frame_right, cv2.COLOR_BGR2GRAY)
        
        # Find checkerboard corners
        ret_left_corners, corners_left = cv2.findChessboardCorners(
            gray_left, pattern_size, None)
        ret_right_corners, corners_right = cv2.findChessboardCorners(
            gray_right, pattern_size, None)
        
        # Draw corners
        display_left = frame_left.copy()
        display_right = frame_right.copy()
        
        if ret_left_corners:
            cv2.drawChessboardCorners(display_left, pattern_size, corners_left, True)
        if ret_right_corners:
            cv2.drawChessboardCorners(display_right, pattern_size, corners_right, True)
        
        # Add status text
        status = "READY" if (ret_left_corners and ret_right_corners) else "NO PATTERN"
        color = (0, 255, 0) if (ret_left_corners and ret_right_corners) else (0, 0, 255)
        
        cv2.putText(display_left, f"Left - {status}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        cv2.putText(display_right, f"Right - {status}", (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        cv2.putText(display_left, f"Captured: {img_count}", (10, 60),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        # Show images
        combined = np.hstack((display_left, display_right))
        cv2.imshow('Stereo Calibration Capture', combined)
        
        # Handle keyboard
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('q'):
            break
        elif key == ord(' '):  # Space bar
            if ret_left_corners and ret_right_corners:
                # Save images
                left_path = os.path.join(output_dir, 'left', f'img_{img_count:03d}.png')
                right_path = os.path.join(output_dir, 'right', f'img_{img_count:03d}.png')
                
                cv2.imwrite(left_path, frame_left)
                cv2.imwrite(right_path, frame_right)
                
                img_count += 1
                print(f"✓ Captured image pair {img_count}")
            else:
                print("✗ Checkerboard not detected in both cameras!")
    
    # Cleanup
    cap_left.release()
    cap_right.release()
    cv2.destroyAllWindows()
    
    print(f"\nCapture complete! {img_count} image pairs saved to {output_dir}/")


def calibrate_stereo(images_dir='calibration_images', pattern_size=(9, 6), 
                     square_size=0.025, output_file='config/stereo_ov9732.yaml'):
    """Calibrate stereo cameras from captured images"""
    
    print("\n" + "="*50)
    print("Stereo Camera Calibration - Processing")
    print("="*50)
    
    # Prepare object points
    objp = np.zeros((pattern_size[0] * pattern_size[1], 3), np.float32)
    objp[:, :2] = np.mgrid[0:pattern_size[0], 0:pattern_size[1]].T.reshape(-1, 2)
    objp *= square_size
    
    # Arrays to store object points and image points
    objpoints = []  # 3D points in real world space
    imgpoints_left = []  # 2D points in left image plane
    imgpoints_right = []  # 2D points in right image plane
    
    # Get image paths
    left_images = sorted(glob.glob(os.path.join(images_dir, 'left', '*.png')))
    right_images = sorted(glob.glob(os.path.join(images_dir, 'right', '*.png')))
    
    if len(left_images) == 0 or len(right_images) == 0:
        print(f"Error: No images found in {images_dir}")
        return
    
    print(f"Found {len(left_images)} image pairs")
    print("Processing images...")
    
    # Process each image pair
    valid_pairs = 0
    for left_path, right_path in zip(left_images, right_images):
        # Read images
        img_left = cv2.imread(left_path)
        img_right = cv2.imread(right_path)
        
        gray_left = cv2.cvtColor(img_left, cv2.COLOR_BGR2GRAY)
        gray_right = cv2.cvtColor(img_right, cv2.COLOR_BGR2GRAY)
        
        # Find corners
        ret_left, corners_left = cv2.findChessboardCorners(gray_left, pattern_size, None)
        ret_right, corners_right = cv2.findChessboardCorners(gray_right, pattern_size, None)
        
        if ret_left and ret_right:
            # Refine corners
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)
            corners_left = cv2.cornerSubPix(gray_left, corners_left, (11, 11), (-1, -1), criteria)
            corners_right = cv2.cornerSubPix(gray_right, corners_right, (11, 11), (-1, -1), criteria)
            
            objpoints.append(objp)
            imgpoints_left.append(corners_left)
            imgpoints_right.append(corners_right)
            valid_pairs += 1
            print(f"✓ Processed: {os.path.basename(left_path)}")
        else:
            print(f"✗ Failed: {os.path.basename(left_path)}")
    
    print(f"\nValid image pairs: {valid_pairs}/{len(left_images)}")
    
    if valid_pairs < 10:
        print("Error: Need at least 10 valid image pairs for calibration")
        return
    
    # Get image size
    img_shape = gray_left.shape[::-1]
    
    print("\nCalibrating left camera...")
    ret_left, mtx_left, dist_left, rvecs_left, tvecs_left = cv2.calibrateCamera(
        objpoints, imgpoints_left, img_shape, None, None)
    
    print("Calibrating right camera...")
    ret_right, mtx_right, dist_right, rvecs_right, tvecs_right = cv2.calibrateCamera(
        objpoints, imgpoints_right, img_shape, None, None)
    
    print("Calibrating stereo system...")
    flags = cv2.CALIB_FIX_INTRINSIC
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 100, 1e-5)
    
    ret_stereo, mtx_left, dist_left, mtx_right, dist_right, R, T, E, F = cv2.stereoCalibrate(
        objpoints, imgpoints_left, imgpoints_right,
        mtx_left, dist_left, mtx_right, dist_right,
        img_shape, criteria=criteria, flags=flags)
    
    print("\n" + "="*50)
    print("Calibration Results")
    print("="*50)
    print(f"\nLeft Camera Intrinsics:")
    print(f"  fx: {mtx_left[0, 0]:.2f}")
    print(f"  fy: {mtx_left[1, 1]:.2f}")
    print(f"  cx: {mtx_left[0, 2]:.2f}")
    print(f"  cy: {mtx_left[1, 2]:.2f}")
    print(f"\nLeft Camera Distortion:")
    print(f"  k1: {dist_left[0, 0]:.6f}")
    print(f"  k2: {dist_left[0, 1]:.6f}")
    print(f"  p1: {dist_left[0, 2]:.6f}")
    print(f"  p2: {dist_left[0, 3]:.6f}")
    print(f"  k3: {dist_left[0, 4]:.6f}")
    
    print(f"\nRight Camera Intrinsics:")
    print(f"  fx: {mtx_right[0, 0]:.2f}")
    print(f"  fy: {mtx_right[1, 1]:.2f}")
    print(f"  cx: {mtx_right[0, 2]:.2f}")
    print(f"  cy: {mtx_right[1, 2]:.2f}")
    print(f"\nRight Camera Distortion:")
    print(f"  k1: {dist_right[0, 0]:.6f}")
    print(f"  k2: {dist_right[0, 1]:.6f}")
    print(f"  p1: {dist_right[0, 2]:.6f}")
    print(f"  p2: {dist_right[0, 3]:.6f}")
    print(f"  k3: {dist_right[0, 4]:.6f}")
    
    # Calculate baseline
    baseline = np.linalg.norm(T)
    print(f"\nStereo Parameters:")
    print(f"  Baseline: {baseline:.4f} m ({baseline*100:.2f} cm)")
    print(f"  Rotation: {R}")
    print(f"  Translation: {T.T}")
    
    # Create transformation matrix
    T_c1_c2 = np.eye(4)
    T_c1_c2[:3, :3] = R
    T_c1_c2[:3, 3] = T.ravel()
    
    # Generate YAML config
    print(f"\nGenerating config file: {output_file}")
    
    config = {
        'Camera.type': 'PinHole',
        'Camera.width': int(img_shape[0]),
        'Camera.height': int(img_shape[1]),
        'Camera.fps': 30.0,
        'Camera.RGB': 0,
        'Camera1.fx': float(mtx_left[0, 0]),
        'Camera1.fy': float(mtx_left[1, 1]),
        'Camera1.cx': float(mtx_left[0, 2]),
        'Camera1.cy': float(mtx_left[1, 2]),
        'Camera1.k1': float(dist_left[0, 0]),
        'Camera1.k2': float(dist_left[0, 1]),
        'Camera1.p1': float(dist_left[0, 2]),
        'Camera1.p2': float(dist_left[0, 3]),
        'Camera1.k3': float(dist_left[0, 4]),
        'Camera2.fx': float(mtx_right[0, 0]),
        'Camera2.fy': float(mtx_right[1, 1]),
        'Camera2.cx': float(mtx_right[0, 2]),
        'Camera2.cy': float(mtx_right[1, 2]),
        'Camera2.k1': float(dist_right[0, 0]),
        'Camera2.k2': float(dist_right[0, 1]),
        'Camera2.p1': float(dist_right[0, 2]),
        'Camera2.p2': float(dist_right[0, 3]),
        'Camera2.k3': float(dist_right[0, 4]),
        'Stereo.b': float(baseline),
        'Stereo.ThDepth': float(baseline * mtx_left[0, 0]),
    }
    
    # Save config
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    print(f"\n{'='*50}")
    print("IMPORTANT: Update the following in your YAML config:")
    print("="*50)
    for key, value in config.items():
        print(f"{key}: {value}")
    
    print("\nCalibration complete!")


def main():
    parser = argparse.ArgumentParser(description='Stereo Camera Calibration')
    parser.add_argument('--mode', choices=['capture', 'calibrate'], required=True,
                       help='Capture images or calibrate from existing images')
    parser.add_argument('--left', type=int, default=0,
                       help='Left camera device ID (for capture mode)')
    parser.add_argument('--right', type=int, default=1,
                       help='Right camera device ID (for capture mode)')
    parser.add_argument('--pattern', type=str, default='9x6',
                       help='Checkerboard pattern size (e.g., 9x6)')
    parser.add_argument('--square-size', type=float, default=0.025,
                       help='Size of checkerboard squares in meters')
    parser.add_argument('--output-dir', type=str, default='calibration_images',
                       help='Directory for calibration images')
    parser.add_argument('--config-file', type=str, default='config/stereo_ov9732.yaml',
                       help='Output config file path')
    
    args = parser.parse_args()
    
    # Parse pattern size
    pattern_size = tuple(map(int, args.pattern.split('x')))
    
    if args.mode == 'capture':
        capture_calibration_images(
            args.left, args.right,
            args.output_dir, pattern_size
        )
    else:  # calibrate
        calibrate_stereo(
            args.output_dir, pattern_size,
            args.square_size, args.config_file
        )


if __name__ == '__main__':
    main()
