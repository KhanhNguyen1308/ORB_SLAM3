#!/usr/bin/env python3
"""
Web Server for ORB_SLAM3 Results Visualization
Displays camera feeds and tracking results on a web interface
"""

from flask import Flask, render_template, Response, jsonify
import cv2
import numpy as np
import json
import time
from threading import Thread
import sys
import os

app = Flask(__name__)

# Global results manager (will be set by main script)
results_manager = None


def encode_frame(frame):
    """Encode frame as JPEG"""
    if frame is None:
        # Create blank frame
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(frame, "No Frame", (250, 240),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
    
    # Encode as JPEG
    ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return buffer.tobytes()


def generate_stream(stream_type='tracked'):
    """Generate video stream"""
    while True:
        if results_manager is None:
            time.sleep(0.1)
            continue
        
        # Get frames
        frames = results_manager.get_frames()
        if len(frames) == 4:
            left, right, tracked, disparity = frames
        else:
            left, right, tracked = frames
            disparity = None
        
        # Select frame based on stream type
        if stream_type == 'left':
            frame = left
        elif stream_type == 'right':
            frame = right
        elif stream_type == 'tracked':
            frame = tracked
        elif stream_type == 'disparity':
            frame = disparity
        elif stream_type == 'stereo':
            # Combine left and right
            if left is not None and right is not None:
                frame = np.hstack((left, right))
            else:
                frame = None
        else:
            frame = None
        
        # Encode frame
        jpeg = encode_frame(frame)
        
        # Yield frame in multipart format
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + jpeg + b'\r\n')
        
        time.sleep(0.033)  # ~30 FPS


@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')


@app.route('/video_feed/<stream_type>')
def video_feed(stream_type):
    """Video streaming route"""
    return Response(generate_stream(stream_type),
                   mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/status')
def status():
    """Get tracking status"""
    if results_manager is None:
        return jsonify({'error': 'SLAM not initialized'})
    
    status_data = results_manager.get_status()
    
    # Format pose if available
    if status_data['pose'] is not None:
        pose = status_data['pose']
        status_data['pose_formatted'] = {
            'position': [float(pose[0]), float(pose[1]), float(pose[2])],
            'rotation': pose[3:].tolist() if len(pose) > 3 else []
        }
    
    return jsonify(status_data)


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'ok', 'timestamp': time.time()})


def run_server(host='0.0.0.0', port=5000, debug=False):
    """Run Flask server"""
    app.run(host=host, port=port, debug=debug, threaded=True)


if __name__ == '__main__':
    print("Starting web server...")
    print("Access at http://<jetson-ip>:5000")
    run_server()
