#!/bin/bash

# Launch Stereo-Inertial SLAM with Web Interface

# Configuration
LEFT_CAMERA=0
RIGHT_CAMERA=1
IMU_BUS=0
IMU_ADDR=0x53
WEB_PORT=5000

echo "=========================================="
echo "ORB_SLAM3 Stereo-Inertial SLAM"
echo "Visual + Inertial Odometry"
echo "=========================================="

# Check IMU
echo "Checking IMU..."
if i2cdetect -y -r $IMU_BUS | grep -q "53\|1d"; then
    echo "✓ IMU detected on I2C bus $IMU_BUS"
    IMU_AVAILABLE=1
else
    echo "✗ IMU not detected - will run stereo-only mode"
    IMU_AVAILABLE=0
fi

echo ""
echo "Left Camera: /dev/video${LEFT_CAMERA}"
echo "Right Camera: /dev/video${RIGHT_CAMERA}"
echo "IMU: I2C bus ${IMU_BUS}, address ${IMU_ADDR}"
echo "Web Interface: http://$(hostname -I | awk '{print $1}'):${WEB_PORT}"
echo "=========================================="
echo ""

# Start web server in background
echo "Starting web server..."
python3 web_server.py &
WEB_PID=$!
sleep 2

# Start appropriate SLAM mode
if [ $IMU_AVAILABLE -eq 1 ]; then
    echo "Starting Stereo-Inertial SLAM..."
    python3 stereo_imu_slam.py \
        --vocab ./Vocabulary/ORBvoc.txt \
        --config ./config/stereo_imu_ov9732.yaml \
        --left ${LEFT_CAMERA} \
        --right ${RIGHT_CAMERA} \
        --imu-bus ${IMU_BUS} \
        --imu-addr ${IMU_ADDR} \
        --no-display
else
    echo "Starting Stereo-Only SLAM..."
    python3 stereo_slam.py \
        --vocab ./Vocabulary/ORBvoc.txt \
        --config ./config/stereo_ov9732.yaml \
        --left ${LEFT_CAMERA} \
        --right ${RIGHT_CAMERA} \
        --no-display
fi

# Cleanup on exit
echo ""
echo "Shutting down..."
kill $WEB_PID 2>/dev/null
echo "Done"
