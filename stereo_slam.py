#!/usr/bin/env python3
"""
ORB_SLAM3 Stereo SLAM with OV9732 USB Cameras on Jetson Nano
Captures from 2 USB cameras and runs ORB_SLAM3 stereo mode
"""

import cv2
import numpy as np
import sys
import os
import time
from threading import Thread, Lock
import argparse


class StereoCamera:
    """Handle stereo camera capture from 2 USB cameras"""
    
    def __init__(self, left_id=0, right_id=1, width=640, height=480, fps=30):
        self.left_id = left_id
        self.right_id = right_id
        self.width = width
        self.height = height
        self.fps = fps
        
        self.left_cap = None
        self.right_cap = None
        self.left_frame = None
        self.right_frame = None
        self.frame_lock = Lock()
        self.running = False
        
    def open(self):
        """Open both cameras"""
        # Open left camera
        self.left_cap = cv2.VideoCapture(self.left_id)
        if not self.left_cap.isOpened():
            raise RuntimeError(f"Cannot open left camera {self.left_id}")
        
        # Open right camera
        self.right_cap = cv2.VideoCapture(self.right_id)
        if not self.right_cap.isOpened():
            self.left_cap.release()
            raise RuntimeError(f"Cannot open right camera {self.right_id}")
        
        # Configure cameras
        for cap in [self.left_cap, self.right_cap]:
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            cap.set(cv2.CAP_PROP_FPS, self.fps)
            # For OV9732, use MJPEG for better performance
            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M','J','P','G'))
            
        print(f"Cameras opened: Left={self.left_id}, Right={self.right_id}")
        print(f"Resolution: {self.width}x{self.height} @ {self.fps}fps")
        
    def read(self):
        """Read synchronized frames from both cameras"""
        ret_left, frame_left = self.left_cap.read()
        ret_right, frame_right = self.right_cap.read()
        
        if ret_left and ret_right:
            return True, frame_left, frame_right
        return False, None, None
    
    def release(self):
        """Release cameras"""
        if self.left_cap:
            self.left_cap.release()
        if self.right_cap:
            self.right_cap.release()
        print("Cameras released")


class ORBSLAM3Wrapper:
    """Wrapper for ORB_SLAM3 C++ library"""
    
    def __init__(self, vocab_path, config_path):
        self.vocab_path = vocab_path
        self.config_path = config_path
        self.slam = None
        self.simulation_mode = False
        self.frame_count = 0
        
        # Load camera parameters for simulation mode
        self.load_camera_params(config_path)
        
        # Check if paths exist
        if not os.path.exists(vocab_path):
            print(f"WARNING: Vocabulary file not found: {vocab_path}")
            print("Running in SIMULATION MODE (no ORB_SLAM3)")
            self.simulation_mode = True
            return
            
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        # Try to import ORB_SLAM3 Python bindings
        try:
            # Add multiple possible paths for Python bindings
            base_dir = os.path.dirname(os.path.abspath(__file__))
            possible_paths = [
                os.path.join(base_dir, "python_bindings/build"),
                os.path.join(base_dir, "build/lib"),
                os.path.join(base_dir, "lib"),
                os.path.join(base_dir, "python_bindings"),
            ]
            
            for path in possible_paths:
                if os.path.exists(path) and path not in sys.path:
                    sys.path.insert(0, path)
            
            # Try different module names
            orbslam_module = None
            try:
                import orbslam3 as orbslam_module
                print("Loaded module: orbslam3")
            except ImportError:
                try:
                    import ORB_SLAM3 as orbslam_module
                    print("Loaded module: ORB_SLAM3")
                except ImportError:
                    pass
            
            if orbslam_module is None:
                raise ImportError("ORB_SLAM3 Python bindings not found")
            
            # Initialize SLAM system
            print(f"Initializing ORB_SLAM3 System...")
            print(f"  Vocabulary: {vocab_path}")
            print(f"  Config: {config_path}")
            
            self.slam = orbslam_module.System(
                vocab_path,
                config_path,
                orbslam_module.Sensor.STEREO
            )
            print("✓ ORB_SLAM3 initialized successfully!")
            print("  Real SLAM tracking enabled")
            
        except ImportError as e:
            print(f"WARNING: ORB_SLAM3 Python bindings not found: {e}")
            print("Running in SIMULATION MODE (camera testing only)")
            print("\nPython bindings search paths:")
            for path in possible_paths:
                exists = "✓" if os.path.exists(path) else "✗"
                print(f"  {exists} {path}")
            print("\nTo enable full SLAM, build Python bindings:")
            print("  cd ~/ORB_SLAM3/python_bindings")
            print("  mkdir build && cd build")
            print("  cmake ..")
            print("  make -j4")
            self.simulation_mode = True
            self.slam = None
        except Exception as e:
            print(f"ERROR initializing ORB_SLAM3: {e}")
            print("Running in SIMULATION MODE")
            self.simulation_mode = True
            self.slam = None
    
    def load_camera_params(self, config_path):
        """Load camera parameters from config file"""
        self.baseline = 0.10  # Default 10cm
        self.fx = 489.0
        
        if os.path.exists(config_path):
            try:
                import yaml
                with open(config_path, 'r') as f:
                    config = yaml.safe_load(f)
                    self.baseline = config.get('Stereo.b', 0.10)
                    self.fx = config.get('Camera1.fx', 489.0)
                    print(f"Loaded config: baseline={self.baseline*100:.1f}cm, fx={self.fx:.1f}")
            except:
                pass
    
    def compute_simple_disparity(self, img_left, img_right):
        """Compute stereo disparity for visualization (simulation mode)"""
        # Convert to grayscale
        gray_left = cv2.cvtColor(img_left, cv2.COLOR_BGR2GRAY)
        gray_right = cv2.cvtColor(img_right, cv2.COLOR_BGR2GRAY)
        
        # Use StereoBM for fast disparity computation
        stereo = cv2.StereoBM_create(numDisparities=64, blockSize=15)
        disparity = stereo.compute(gray_left, gray_right)
        
        # Normalize for visualization
        disparity_vis = cv2.normalize(disparity, None, 0, 255, cv2.NORM_MINMAX, cv2.CV_8U)
        disparity_colored = cv2.applyColorMap(disparity_vis, cv2.COLORMAP_JET)
        
        return disparity_colored
    
    def process_stereo(self, img_left, img_right, timestamp):
        """Process stereo image pair"""
        if self.slam is not None:
            # Convert to grayscale if needed
            if len(img_left.shape) == 3:
                img_left_gray = cv2.cvtColor(img_left, cv2.COLOR_BGR2GRAY)
            else:
                img_left_gray = img_left
            if len(img_right.shape) == 3:
                img_right_gray = cv2.cvtColor(img_right, cv2.COLOR_BGR2GRAY)
            else:
                img_right_gray = img_right
            
            # Track stereo
            pose = self.slam.TrackStereo(img_left_gray, img_right_gray, timestamp)
            return pose
        else:
            # Simulation mode - generate fake movement
            self.frame_count += 1
            if self.frame_count % 30 == 0:
                t = self.frame_count / 30.0
                # Simulate forward movement with some noise
                x = 0.0 + np.random.randn() * 0.01
                y = 0.0 + np.random.randn() * 0.01
                z = t * 0.05  # Moving forward
                return np.array([x, y, z])
        return None
    
    def shutdown(self):
        """Shutdown SLAM system"""
        if self.slam is not None:
            self.slam.Shutdown()
            print("ORB_SLAM3 shutdown")


class ResultsManager:
    """Manage SLAM results for web display"""
    
    def __init__(self):
        self.left_frame = None
        self.right_frame = None
        self.tracked_frame = None
        self.disparity_frame = None
        self.trajectory = []
        self.last_pose = None
        self.lock = Lock()
        self.fps = 0
        self.num_features = 0
        self.tracking_state = "INITIALIZING"
        
    def update(self, left, right, tracked, pose, fps, num_features=0):
        """Update results"""
        with self.lock:
            self.left_frame = left.copy() if left is not None else None
            self.right_frame = right.copy() if right is not None else None
            self.tracked_frame = tracked.copy() if tracked is not None else None
            self.last_pose = pose
            self.fps = fps
            self.num_features = num_features
            
            if pose is not None:
                self.trajectory.append(pose)
                self.tracking_state = "TRACKING"
            else:
                self.tracking_state = "LOST"
    
    def get_frames(self):
        """Get current frames"""
        with self.lock:
            return (
                self.left_frame.copy() if self.left_frame is not None else None,
                self.right_frame.copy() if self.right_frame is not None else None,
                self.tracked_frame.copy() if self.tracked_frame is not None else None,
                self.disparity_frame.copy() if self.disparity_frame is not None else None
            )
    
    def get_status(self):
        """Get tracking status"""
        with self.lock:
            return {
                'fps': self.fps,
                'num_features': self.num_features,
                'tracking_state': self.tracking_state,
                'trajectory_points': len(self.trajectory),
                'pose': self.last_pose
            }


def draw_features(img, num_features=0):
    """Draw feature detection visualization"""
    # Simple feature detection for visualization
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    corners = cv2.goodFeaturesToTrack(gray, maxCorners=500, qualityLevel=0.01, minDistance=10)
    
    result_img = img.copy()
    if corners is not None:
        for corner in corners:
            x, y = corner.ravel()
            cv2.circle(result_img, (int(x), int(y)), 3, (0, 255, 0), -1)
        num_features = len(corners)
    
    return result_img, num_features


def main():
    parser = argparse.ArgumentParser(description='ORB_SLAM3 Stereo on Jetson Nano')
    parser.add_argument('--vocab', type=str, 
                       default='./Vocabulary/ORBvoc.txt',
                       help='Path to ORB vocabulary file')
    parser.add_argument('--config', type=str,
                       default='./config/stereo_ov9732.yaml',
                       help='Path to camera configuration file')
    parser.add_argument('--left', type=int, default=0,
                       help='Left camera device ID')
    parser.add_argument('--right', type=int, default=1,
                       help='Right camera device ID')
    parser.add_argument('--width', type=int, default=640,
                       help='Camera width')
    parser.add_argument('--height', type=int, default=480,
                       help='Camera height')
    parser.add_argument('--fps', type=int, default=30,
                       help='Camera FPS')
    parser.add_argument('--no-display', action='store_true',
                       help='Disable local display (for headless mode)')
    
    args = parser.parse_args()
    
    # Create results manager (shared with web server)
    global results_manager
    results_manager = ResultsManager()
    
    # Initialize cameras
    print("Initializing stereo cameras...")
    camera = StereoCamera(
        left_id=args.left,
        right_id=args.right,
        width=args.width,
        height=args.height,
        fps=args.fps
    )
    
    try:
        camera.open()
    except RuntimeError as e:
        print(f"Error: {e}")
        return 1
    
    # Initialize ORB_SLAM3
    print("Initializing ORB_SLAM3...")
    try:
        slam = ORBSLAM3Wrapper(args.vocab, args.config)
    except FileNotFoundError as e:
        print(f"Error: {e}")
        camera.release()
        return 1
    
    # Get Jetson IP
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        jetson_ip = s.getsockname()[0]
        s.close()
    except:
        jetson_ip = "<jetson-ip>"
    
    print("\n" + "="*60)
    if slam.simulation_mode:
        print("  ORB_SLAM3 - SIMULATION MODE (Testing Only)")
    else:
        print("  ORB_SLAM3 Stereo SLAM - REAL TRACKING ACTIVE")
    print("="*60)
    print(f"🌐 Web interface: http://{jetson_ip}:5000")
    print("⌨️  Press 'q' to quit")
    print("="*60 + "\n")
    
    # Main loop
    frame_count = 0
    start_time = time.time()
    
    try:
        while True:
            # Read frames
            ret, left_frame, right_frame = camera.read()
            if not ret:
                print("Failed to read frames")
                break
            
            # Get timestamp
            timestamp = time.time()
            
            # Process with SLAM
            pose = slam.process_stereo(left_frame, right_frame, timestamp)
            
            # Create visualization
            tracked_frame, num_features = draw_features(left_frame)
            
            # In simulation mode, also compute disparity map
            disparity_frame = None
            if slam.simulation_mode:
                try:
                    disparity_frame = slam.compute_simple_disparity(left_frame, right_frame)
                except:
                    pass
            
            # Add text overlay
            frame_count += 1
            elapsed = time.time() - start_time
            fps = frame_count / elapsed if elapsed > 0 else 0
            
            # Status color
            if slam.simulation_mode:
                status_text = "SIMULATION MODE"
                status_color = (0, 165, 255)  # Orange
            elif pose is not None:
                status_text = "TRACKING"
                status_color = (0, 255, 0)  # Green
            else:
                status_text = "LOST"
                status_color = (0, 0, 255)  # Red
            
            cv2.putText(tracked_frame, f"FPS: {fps:.1f}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(tracked_frame, f"Features: {num_features}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(tracked_frame, status_text, (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
            
            if pose is not None:
                cv2.putText(tracked_frame, f"Z: {pose[2]:.2f}m", (10, 120),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            
            # Update results manager with disparity if available
            if disparity_frame is not None:
                results_manager.disparity_frame = disparity_frame
            results_manager.update(left_frame, right_frame, tracked_frame, 
                                  pose, fps, num_features)
            
            # Display locally if not headless
            if not args.no_display:
                # Combine left and right for display
                combined = np.hstack((left_frame, right_frame))
                cv2.imshow('Stereo Input', combined)
                cv2.imshow('Tracked', tracked_frame)
                
                # Show disparity if in simulation mode
                if disparity_frame is not None:
                    cv2.imshow('Depth Map (Simulation)', disparity_frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
            
            # Print status periodically
            if frame_count % 30 == 0:
                mode_str = "[SIM]" if slam.simulation_mode else "[SLAM]"
                status_str = "OK" if pose is not None else "LOST"
                print(f"{mode_str} Frame {frame_count}: FPS={fps:.1f}, "
                      f"Features={num_features}, Tracking={status_str}")
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    
    finally:
        # Cleanup
        print("\nShutting down...")
        slam.shutdown()
        camera.release()
        cv2.destroyAllWindows()
        print("Done")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
