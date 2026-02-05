#!/usr/bin/env python3
"""
Integrated launcher for ORB_SLAM3 with web interface
Runs both SLAM system and web server in the same Python process
"""

import sys
import argparse
import time
from threading import Thread
import signal

# Import our modules
import stereo_slam
import web_server


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully"""
    print("\n\nShutting down...")
    sys.exit(0)


def main():
    parser = argparse.ArgumentParser(
        description='ORB_SLAM3 Stereo SLAM with Web Interface on Jetson Nano')
    
    # SLAM parameters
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
    
    # Web server parameters
    parser.add_argument('--host', type=str, default='0.0.0.0',
                       help='Web server host')
    parser.add_argument('--port', type=int, default=5000,
                       help='Web server port')
    
    args = parser.parse_args()
    
    # Setup signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    print("\n" + "="*60)
    print("  ORB_SLAM3 Stereo SLAM - Jetson Nano")
    print("  Visual SLAM with OV9732 Cameras")
    print("="*60)
    print(f"\n📷 Camera Configuration:")
    print(f"  Left:  /dev/video{args.left}")
    print(f"  Right: /dev/video{args.right}")
    print(f"  Resolution: {args.width}x{args.height} @ {args.fps}fps")
    print(f"\n🌐 Web Interface:")
    print(f"  URL: http://{args.host}:{args.port}")
    print(f"  Access from browser on same network")
    print(f"\n📁 Configuration:")
    print(f"  Vocabulary: {args.vocab}")
    print(f"  Config: {args.config}")
    print("\n" + "="*60 + "\n")
    
    # Create shared results manager
    results_manager = stereo_slam.ResultsManager()
    
    # Share with web server module
    web_server.results_manager = results_manager
    stereo_slam.results_manager = results_manager
    
    # Start web server in background thread
    print("🚀 Starting web server...")
    web_thread = Thread(
        target=web_server.run_server,
        args=(args.host, args.port, False),
        daemon=True
    )
    web_thread.start()
    time.sleep(2)
    
    print(f"✓ Web interface ready at http://{args.host}:{args.port}")
    print("\n🎥 Starting SLAM system...\n")
    
    # Prepare SLAM arguments
    sys.argv = [
        'stereo_slam.py',
        '--vocab', args.vocab,
        '--config', args.config,
        '--left', str(args.left),
        '--right', str(args.right),
        '--width', str(args.width),
        '--height', str(args.height),
        '--fps', str(args.fps),
        '--no-display'
    ]
    
    # Run SLAM in main thread
    try:
        stereo_slam.main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    finally:
        print("\n👋 Goodbye!")


if __name__ == '__main__':
    main()
