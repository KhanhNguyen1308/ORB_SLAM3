#!/usr/bin/env python3
"""
ORB_SLAM3 Stereo-Inertial SLAM with OV9732 Cameras + ADXL345 IMU
Combines visual and inertial data for improved tracking
"""

import cv2
import numpy as np
import sys
import os
import time
from threading import Thread, Lock
import argparse
from collections import deque
from flask import Flask, render_template, Response, jsonify

# Import our modules
from stereo_slam import StereoCamera, ResultsManager, draw_features
from imu_reader import IMUReader, ADXL345


class StereoInertialSLAM:
    """ORB_SLAM3 Stereo-Inertial SLAM System"""
    
    def __init__(self, vocab_path, config_path):
        self.vocab_path = vocab_path
        self.config_path = config_path
        self.slam = None
        self.simulation_mode = False
        self.frame_count = 0
        
        # Load config
        self.load_config(config_path)
        
        # Check files
        if not os.path.exists(vocab_path):
            print(f"WARNING: Vocabulary file not found: {vocab_path}")
            print("Running in SIMULATION MODE")
            self.simulation_mode = True
            return
        
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Config file not found: {config_path}")
        
        # Try to import ORB_SLAM3
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            possible_paths = [
                os.path.join(base_dir, "python_bindings/build"),
                os.path.join(base_dir, "build/lib"),
                os.path.join(base_dir, "lib"),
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
            
            # Initialize SLAM with IMU mode
            print(f"Initializing ORB_SLAM3 Stereo-Inertial System...")
            print(f"  Vocabulary: {vocab_path}")
            print(f"  Config: {config_path}")
            
            # Disable viewer for headless operation
            self.slam = orbslam_module.System(
                vocab_path,
                config_path,
                orbslam_module.Sensor.IMU_STEREO,
                False  # useViewer=False for headless mode
            )
            print("✓ ORB_SLAM3 Stereo-Inertial initialized!")
            
        except Exception as e:
            print(f"WARNING: Could not initialize ORB_SLAM3: {e}")
            print("Running in SIMULATION MODE")
            self.simulation_mode = True
            self.slam = None
    
    def load_config(self, config_path):
        """Load configuration parameters"""
        self.baseline = 0.10
        self.fx = 489.0
        
        if os.path.exists(config_path):
            try:
                import yaml
                with open(config_path, 'r') as f:
                    config = yaml.safe_load(f)
                    self.baseline = config.get('Stereo.b', 0.10)
                    self.fx = config.get('Camera.fx', 489.0)  # Changed from Camera1.fx
                    print(f"Loaded config: baseline={self.baseline*100:.1f}cm, fx={self.fx:.1f}")
            except:
                pass
    
    def process_stereo_imu(self, img_left, img_right, imu_measurements, timestamp):
        """
        Process stereo images with IMU data
        
        Args:
            img_left: Left camera image
            img_right: Right camera image
            imu_measurements: List of IMU readings since last frame
            timestamp: Current timestamp
        """
        if self.slam is not None:
            # Convert to grayscale
            if len(img_left.shape) == 3:
                img_left_gray = cv2.cvtColor(img_left, cv2.COLOR_BGR2GRAY)
            else:
                img_left_gray = img_left
            
            if len(img_right.shape) == 3:
                img_right_gray = cv2.cvtColor(img_right, cv2.COLOR_BGR2GRAY)
            else:
                img_right_gray = img_right
            
            # Track with IMU measurements
            # Note: API depends on ORB_SLAM3 Python bindings implementation
            try:
                pose = self.slam.process_image_stereo_imu(img_left_gray, img_right_gray, 
                                                         imu_measurements, timestamp)
                return pose
            except Exception as e:
                # Try different API variations
                try:
                    pose = self.slam.process_image_stereo(img_left_gray, img_right_gray, timestamp)
                    return pose
                except:
                    try:
                        pose = self.slam.track_stereo(img_left_gray, img_right_gray, timestamp)
                        return pose
                    except:
                        return None
        else:
            # Simulation mode
            self.frame_count += 1
            if self.frame_count % 30 == 0:
                t = self.frame_count / 30.0
                x = 0.0 + np.random.randn() * 0.01
                y = 0.0 + np.random.randn() * 0.01
                z = t * 0.05
                return np.array([x, y, z])
        
        return None
    
    def shutdown(self):
        """Shutdown SLAM system"""
        if self.slam is not None:
            try:
                self.slam.shutdown()
            except:
                try:
                    self.slam.stop()
                except:
                    pass
            print("ORB_SLAM3 shutdown")


class IMUBuffer:
    """Buffer to store IMU measurements between frames"""
    
    def __init__(self, max_size=1000):
        self.buffer = deque(maxlen=max_size)
        self.lock = Lock()
    
    def add(self, accel, gyro, timestamp):
        """Add IMU measurement"""
        with self.lock:
            self.buffer.append({
                'accel': accel,
                'gyro': gyro,
                'timestamp': timestamp
            })
    
    def get_since(self, timestamp):
        """Get all measurements since given timestamp"""
        with self.lock:
            measurements = []
            for m in self.buffer:
                if m['timestamp'] > timestamp:
                    measurements.append(m)
            return measurements
    
    def clear_before(self, timestamp):
        """Clear old measurements"""
        with self.lock:
            while len(self.buffer) > 0 and self.buffer[0]['timestamp'] < timestamp:
                self.buffer.popleft()


# Flask web server
app = Flask(__name__)

def encode_frame(frame):
    """Encode frame as JPEG"""
    if frame is None:
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(frame, "No Frame", (250, 240),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return buffer.tobytes()

def generate_stream(stream_type='tracked'):
    """Generate video stream"""
    global results_manager
    while True:
        if results_manager is None:
            time.sleep(0.1)
            continue
        frames = results_manager.get_frames()
        if len(frames) == 4:
            left, right, tracked, disparity = frames
        else:
            left, right, tracked = frames
            disparity = None
        
        if stream_type == 'left':
            frame = left
        elif stream_type == 'right':
            frame = right
        elif stream_type == 'tracked':
            frame = tracked
        elif stream_type == 'disparity':
            frame = disparity
        else:
            frame = tracked
        
        frame_bytes = encode_frame(frame)
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
        time.sleep(0.03)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed/<stream_type>')
def video_feed(stream_type):
    return Response(generate_stream(stream_type),
                   mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/status')
def status():
    global results_manager
    if results_manager is None:
        return jsonify({'status': 'initializing'})
    return jsonify(results_manager.get_status())

def start_web_server(port=5000):
    """Start Flask web server in a thread"""
    app.run(host='0.0.0.0', port=port, threaded=True, debug=False, use_reloader=False)


def main():
    parser = argparse.ArgumentParser(description='ORB_SLAM3 Stereo-Inertial SLAM')
    parser.add_argument('--vocab', type=str, 
                       default='./Vocabulary/ORBvoc.txt',
                       help='Path to ORB vocabulary file')
    parser.add_argument('--config', type=str,
                       default='./config/stereo_imu_ov9732.yaml',
                       help='Path to config file')
    parser.add_argument('--left', type=int, default=0, help='Left camera ID')
    parser.add_argument('--right', type=int, default=1, help='Right camera ID')
    parser.add_argument('--width', type=int, default=640, help='Camera width')
    parser.add_argument('--height', type=int, default=480, help='Camera height')
    parser.add_argument('--fps', type=int, default=30, help='Camera FPS')
    parser.add_argument('--imu-bus', type=int, default=1, help='IMU I2C bus')
    parser.add_argument('--imu-addr', type=lambda x: int(x, 0), default=ADXL345.ADDR_DEFAULT,
                       help='IMU I2C address')
    parser.add_argument('--no-display', action='store_true', help='Headless mode')
    
    args = parser.parse_args()
    
    # Create results manager
    global results_manager
    results_manager = ResultsManager()
    
    # Start web server in background thread
    print("\nStarting web server...")
    web_thread = Thread(target=start_web_server, args=(5000,), daemon=True)
    web_thread.start()
    time.sleep(1)  # Give web server time to start
    
    # Initialize cameras
    print("\n" + "="*70)
    print("  ORB_SLAM3 Stereo-Inertial SLAM - Jetson Nano")
    print("  Visual + Inertial Odometry")
    print("="*70)
    print("\nInitializing stereo cameras...")
    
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
    
    # Initialize IMU
    print("\nInitializing IMU (ADXL345)...")
    imu_reader = IMUReader(bus_number=args.imu_bus, address=args.imu_addr, rate=100)
    
    if not imu_reader.open():
        print("WARNING: IMU not available, running stereo-only mode")
        imu_available = False
    else:
        imu_reader.start()
        imu_available = True
        print("✓ IMU reader started")
    
    # Initialize SLAM
    print("\nInitializing ORB_SLAM3...")
    slam = StereoInertialSLAM(args.vocab, args.config)
    
    # IMU buffer
    imu_buffer = IMUBuffer()
    
    # Get Jetson IP
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        jetson_ip = s.getsockname()[0]
        s.close()
    except:
        jetson_ip = "<jetson-ip>"
    
    print("\n" + "="*70)
    if slam.simulation_mode:
        print("  SIMULATION MODE (Testing)")
    else:
        print("  STEREO-INERTIAL SLAM ACTIVE")
    print("="*70)
    print(f"🌐 Web interface: http://{jetson_ip}:5000")
    if imu_available:
        print(f"📡 IMU: ADXL345 @ I2C bus {args.imu_bus}, addr 0x{args.imu_addr:02X}")
    else:
        print("📡 IMU: Not available (stereo-only mode)")
    print("⌨️  Press 'q' to quit")
    print("="*70 + "\n")
    
    # Main loop
    frame_count = 0
    start_time = time.time()
    last_imu_timestamp = time.time()
    
    try:
        while True:
            # Read IMU data (background thread is continuously reading)
            if imu_available:
                accel, gyro, imu_timestamp = imu_reader.get_latest()
                if accel is not None and imu_timestamp > last_imu_timestamp:
                    imu_buffer.add(accel, gyro, imu_timestamp)
            
            # Read camera frames
            ret, left_frame, right_frame = camera.read()
            if not ret:
                print("Failed to read frames")
                break
            
            timestamp = time.time()
            
            # Get IMU measurements since last frame
            imu_measurements = imu_buffer.get_since(last_imu_timestamp) if imu_available else []
            last_imu_timestamp = timestamp
            
            # Process with SLAM
            pose = slam.process_stereo_imu(left_frame, right_frame, imu_measurements, timestamp)
            
            # Create visualization
            tracked_frame, num_features = draw_features(left_frame)
            
            # Calculate FPS
            frame_count += 1
            elapsed = time.time() - start_time
            fps = frame_count / elapsed if elapsed > 0 else 0
            
            # Status
            if slam.simulation_mode:
                status_text = "SIMULATION"
                status_color = (0, 165, 255)
            elif pose is not None:
                status_text = "TRACKING"
                status_color = (0, 255, 0)
            else:
                status_text = "LOST"
                status_color = (0, 0, 255)
            
            # Add overlays
            cv2.putText(tracked_frame, f"FPS: {fps:.1f}", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(tracked_frame, f"Features: {num_features}", (10, 60),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.putText(tracked_frame, status_text, (10, 90),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)
            
            if imu_available:
                accel, gyro, _ = imu_reader.get_latest()
                if accel is not None:
                    cv2.putText(tracked_frame, f"IMU: {np.linalg.norm(accel):.1f}m/s²", 
                               (10, 120), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
            
            if pose is not None and len(pose) >= 3:
                cv2.putText(tracked_frame, f"Pos: [{pose[0]:.2f}, {pose[1]:.2f}, {pose[2]:.2f}]", 
                           (10, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
            
            # Update results manager
            results_manager.update(left_frame, right_frame, tracked_frame,
                                  pose, fps, num_features)
            
            # Display
            if not args.no_display:
                combined = np.hstack((left_frame, right_frame))
                cv2.imshow('Stereo Input', combined)
                cv2.imshow('Tracked', tracked_frame)
                
                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
            
            # Print status
            if frame_count % 30 == 0:
                mode = "[SIM]" if slam.simulation_mode else "[VI-SLAM]"
                imu_str = f"IMU:{len(imu_measurements)}" if imu_available else "NO-IMU"
                print(f"{mode} Frame {frame_count}: FPS={fps:.1f}, "
                      f"Features={num_features}, {imu_str}, "
                      f"Tracking={'OK' if pose is not None else 'LOST'}")
            
            # Clear old IMU data
            imu_buffer.clear_before(timestamp - 1.0)
    
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    
    finally:
        print("\nShutting down...")
        slam.shutdown()
        camera.release()
        if imu_available:
            imu_reader.close()
        cv2.destroyAllWindows()
        print("Done")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
