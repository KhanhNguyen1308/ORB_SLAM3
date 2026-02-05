#!/usr/bin/env python3
"""
Quick camera test script
Test if both cameras are working before running full SLAM
"""

import cv2
import sys

def test_cameras(left_id=0, right_id=1):
    """Test both cameras"""
    print("="*50)
    print("Camera Test Script")
    print("="*50)
    
    # Open cameras
    print(f"\nOpening camera {left_id} (left)...")
    cap_left = cv2.VideoCapture(left_id)
    if not cap_left.isOpened():
        print(f"ERROR: Cannot open camera {left_id}")
        return False
    print("✓ Left camera OK")
    
    print(f"\nOpening camera {right_id} (right)...")
    cap_right = cv2.VideoCapture(right_id)
    if not cap_right.isOpened():
        print(f"ERROR: Cannot open camera {right_id}")
        cap_left.release()
        return False
    print("✓ Right camera OK")
    
    # Set resolution
    for cap in [cap_left, cap_right]:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M','J','P','G'))
    
    # Get actual settings
    left_width = cap_left.get(cv2.CAP_PROP_FRAME_WIDTH)
    left_height = cap_left.get(cv2.CAP_PROP_FRAME_HEIGHT)
    left_fps = cap_left.get(cv2.CAP_PROP_FPS)
    
    print(f"\nCamera settings:")
    print(f"  Resolution: {int(left_width)}x{int(left_height)}")
    print(f"  FPS: {left_fps:.1f}")
    
    # Test capture
    print("\nTesting capture...")
    ret_left, frame_left = cap_left.read()
    ret_right, frame_right = cap_right.read()
    
    if not ret_left or not ret_right:
        print("ERROR: Cannot read frames")
        cap_left.release()
        cap_right.release()
        return False
    
    print("✓ Capture working")
    print(f"  Left frame shape: {frame_left.shape}")
    print(f"  Right frame shape: {frame_right.shape}")
    
    # Display test
    print("\nDisplaying cameras... Press 'q' to quit, 's' to save snapshot")
    frame_count = 0
    
    try:
        while True:
            ret_left, frame_left = cap_left.read()
            ret_right, frame_right = cap_right.read()
            
            if not ret_left or not ret_right:
                break
            
            # Add labels
            cv2.putText(frame_left, "LEFT", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.putText(frame_right, "RIGHT", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # Combine
            combined = cv2.hstack((frame_left, frame_right))
            cv2.imshow('Camera Test - Left | Right', combined)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                cv2.imwrite(f'snapshot_left_{frame_count}.jpg', frame_left)
                cv2.imwrite(f'snapshot_right_{frame_count}.jpg', frame_right)
                print(f"Saved snapshot_{frame_count}.jpg")
                frame_count += 1
    
    except KeyboardInterrupt:
        print("\nInterrupted")
    
    finally:
        cap_left.release()
        cap_right.release()
        cv2.destroyAllWindows()
    
    print("\n" + "="*50)
    print("Camera test completed successfully!")
    print("="*50)
    return True

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Test stereo cameras')
    parser.add_argument('--left', type=int, default=0, help='Left camera ID')
    parser.add_argument('--right', type=int, default=1, help='Right camera ID')
    args = parser.parse_args()
    
    success = test_cameras(args.left, args.right)
    sys.exit(0 if success else 1)
