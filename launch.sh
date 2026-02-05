#!/bin/bash

# Launch script for ORB_SLAM3 Stereo SLAM on Jetson Nano
# This script starts both the SLAM system and web server

# Configuration
LEFT_CAMERA=0
RIGHT_CAMERA=1
WEB_PORT=5000

# Check if ORB_SLAM3 is built
if [ ! -d "build" ]; then
    echo "Error: ORB_SLAM3 not built. Please build ORB_SLAM3 first."
    echo "See SETUP.md for instructions."
    exit 1
fi

# Check if vocabulary exists
if [ ! -f "Vocabulary/ORBvoc.txt" ]; then
    echo "Error: ORB vocabulary not found at Vocabulary/ORBvoc.txt"
    exit 1
fi

echo "=========================================="
echo "ORB_SLAM3 Stereo SLAM - Jetson Nano"
echo "=========================================="
echo "Left Camera: /dev/video${LEFT_CAMERA}"
echo "Right Camera: /dev/video${RIGHT_CAMERA}"
echo "Web Interface: http://$(hostname -I | awk '{print $1}'):${WEB_PORT}"
echo "=========================================="
echo ""

# Start web server in background
echo "Starting web server..."
python3 web_server.py &
WEB_PID=$!
sleep 2

# Start SLAM system
echo "Starting SLAM system..."
python3 stereo_slam.py \
    --vocab ./Vocabulary/ORBvoc.txt \
    --config ./config/stereo_ov9732.yaml \
    --left ${LEFT_CAMERA} \
    --right ${RIGHT_CAMERA} \
    --no-display

# Cleanup on exit
echo ""
echo "Shutting down..."
kill $WEB_PID 2>/dev/null
echo "Done"
