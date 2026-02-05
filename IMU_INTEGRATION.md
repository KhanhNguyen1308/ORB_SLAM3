# ORB_SLAM3 với IMU - Hướng dẫn đầy đủ

## 🎉 Đã hoàn thành!

Hệ thống Visual-Inertial SLAM đã được tích hợp hoàn chỉnh:

✅ **Stereo cameras** - OV9732 USB cameras  
✅ **IMU support** - ADXL345 accelerometer  
✅ **ORB_SLAM3** - Stereo-Inertial mode  
✅ **Web interface** - Real-time visualization  
✅ **Calibration tools** - Camera + IMU calibration  

## 📦 Files đã tạo

### Core System
1. **[stereo_imu_slam.py](stereo_imu_slam.py)** - Main stereo-inertial SLAM script
2. **[imu_reader.py](imu_reader.py)** - ADXL345 IMU driver với I2C
3. **[calibrate_imu.py](calibrate_imu.py)** - IMU calibration tool
4. **[config/stereo_imu_ov9732.yaml](config/stereo_imu_ov9732.yaml)** - Config cho stereo + IMU

### Launch Scripts
5. **[launch_imu.sh](launch_imu.sh)** - Bash script tự động detect IMU
6. Updated **[requirements.txt](requirements.txt)** - Thêm smbus2, PyYAML

### Documentation
7. **[IMU_SETUP.md](IMU_SETUP.md)** - Chi tiết setup và troubleshooting
8. Updated **[QUICKSTART.md](QUICKSTART.md)** - Thêm instructions cho IMU mode

## 🚀 Quick Start

### Bước 1: Kết nối hardware

```
ADXL345      →    Jetson Nano
---------          -----------
VCC (3.3V)   →    Pin 1 (3.3V)
GND          →    Pin 6 (GND)
SDA          →    Pin 3 (SDA - I2C0)
SCL          →    Pin 5 (SCL - I2C0)
SDO          →    GND (for addr 0x53)
```

### Bước 2: Install dependencies

```bash
# I2C tools
sudo apt-get install -y i2c-tools

# Python packages
pip3 install smbus2 PyYAML

# Or all at once
pip3 install -r requirements.txt
```

### Bước 3: Verify I2C connection

```bash
# Scan I2C bus 0
sudo i2cdetect -y -r 0

# Should show:
#      0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f
# ...
# 50:  -- -- -- 53 -- -- -- -- -- -- -- -- -- -- -- --
```

### Bước 4: Test IMU

```bash
cd ~/ORB_SLAM3

# Quick test
python3 imu_reader.py --bus 0 --address 0x53 --duration 10

# Should see:
# ✓ ADXL345 initialized at I2C bus 0, address 0x53
# Reading IMU data...
```

### Bước 5: Calibrate IMU (recommended)

```bash
# Noise test (place on flat surface)
python3 calibrate_imu.py --mode test --duration 60

# Full calibration (6 orientations)
python3 calibrate_imu.py --mode calibrate --duration 10
```

### Bước 6: Run SLAM!

```bash
# Option 1: Auto-detect IMU
chmod +x launch_imu.sh
./launch_imu.sh

# Option 2: Manual with IMU
python3 stereo_imu_slam.py

# Option 3: Stereo only (no IMU)
python3 run_slam.py
```

### Bước 7: Access web interface

```
http://<jetson-ip>:5000
```

## 📊 What You'll See

### Terminal Output:

```
======================================================================
  ORB_SLAM3 Stereo-Inertial SLAM - Jetson Nano
  Visual + Inertial Odometry
======================================================================

Initializing stereo cameras...
Cameras opened: Left=0, Right=1
Resolution: 640x480 @ 30fps

Initializing IMU (ADXL345)...
✓ ADXL345 initialized at I2C bus 0, address 0x53
  Range: ±16g, Rate: 100Hz
✓ IMU reader started

Initializing ORB_SLAM3...
Loaded module: orbslam3
✓ ORB_SLAM3 Stereo-Inertial initialized!

======================================================================
  STEREO-INERTIAL SLAM ACTIVE
======================================================================
🌐 Web interface: http://192.168.2.13:5000
📡 IMU: ADXL345 @ I2C bus 0, addr 0x53
⌨️  Press 'q' to quit
======================================================================

[VI-SLAM] Frame 30: FPS=23.5, Features=487, IMU:12, Tracking=OK
[VI-SLAM] Frame 60: FPS=24.1, Features=512, IMU:11, Tracking=OK
...
```

### Web Interface Shows:

1. **Tracked View** - Features + tracking status
2. **Stereo Input** - Raw camera feeds
3. **Depth Map** - Disparity visualization
4. **Status Panel**:
   - FPS
   - Number of features
   - Tracking state
   - IMU status
   - Camera position (X, Y, Z)

## 🎯 Mode Comparison

| Feature | Stereo Only | Stereo + IMU |
|---------|-------------|--------------|
| **Hardware** | 2 cameras | 2 cameras + IMU |
| **FPS** | ~25-30 | ~20-25 |
| **Tracking** | Good | Better |
| **Robustness** | Medium | Better |
| **Fast motion** | OK | Better |
| **Texture-less** | Challenging | Better |
| **Scale drift** | Some drift | Less drift |
| **Setup** | Easy | Medium |

## ⚙️ Configuration

### Camera Parameters (same for both modes)
```yaml
# Baseline: 10cm, Focal: 489
Camera1.fx: 489.0
Stereo.b: 0.10
```

### IMU Parameters (stereo_imu_ov9732.yaml)
```yaml
IMU.NoiseAcc: 0.0038      # From calibration
IMU.NoiseGyro: 0.01       # Estimated
IMU.Frequency: 100.0      # Hz
```

## 🔧 Troubleshooting

### IMU not detected

```bash
# 1. Check wiring
# 2. Check I2C
sudo i2cdetect -y -r 0

# 3. Check permissions
sudo usermod -a -G i2c $USER
# Logout/login

# 4. Try alternate address
python3 imu_reader.py --address 0x1D
```

### High IMU noise

```bash
# 1. Check mounting (should be rigid)
# 2. Reduce vibration
# 3. Recalibrate
python3 calibrate_imu.py --mode calibrate
```

### Tracking worse with IMU

```bash
# 1. Test without IMU first
python3 run_slam.py

# 2. Check IMU calibration
python3 calibrate_imu.py --mode test --duration 60

# 3. Adjust noise parameters in config
```

## 📈 Performance Tips

### To increase FPS:
```bash
# Lower resolution
python3 stereo_imu_slam.py --width 320 --height 240

# Max Jetson performance
sudo nvpmodel -m 0
sudo jetson_clocks

# Reduce features
# Edit config: ORBextractor.nFeatures: 600
```

### To improve tracking:
```bash
# 1. Good lighting
# 2. Textured environment
# 3. Smooth camera motion
# 4. Calibrated cameras
# 5. Calibrated IMU
```

## ⚠️ Important Notes

### ADXL345 Limitations

**ADXL345 = Accelerometer only (NO gyroscope!)**

Current implementation:
- ✓ Reads acceleration (3-axis)
- ⚠️ Estimates angular velocity from accel changes
- ✗ Not as accurate as real gyroscope

**For better results, consider:**
- **MPU6050** - Has real gyroscope (~$2)
- **MPU9250** - Gyro + magnetometer (~$5)
- **BMI088** - High performance (~$10)

All use same I2C interface, easy upgrade!

### Synchronization

Camera-IMU synchronization is software-based:
- IMU runs at 100Hz in background thread
- Frames captured at ~30Hz
- IMU measurements buffered between frames
- Good enough for most applications
- For better sync, use hardware timestamps

## 🎓 Learning Resources

- **[IMU_SETUP.md](IMU_SETUP.md)** - Detailed IMU setup guide
- **[SIMULATION_MODE.md](SIMULATION_MODE.md)** - Testing without ORB_SLAM3
- **[BUILD_PYTHON_BINDINGS.md](BUILD_PYTHON_BINDINGS.md)** - Building ORB_SLAM3 bindings

## 🐛 Debug Commands

```bash
# Check all components
python3 check_installation.py

# Test cameras
python3 test_cameras.py

# Test IMU
python3 imu_reader.py

# Test IMU calibration
python3 calibrate_imu.py --mode test --duration 10

# Run with verbose
python3 stereo_imu_slam.py --help
```

## 📞 Command Reference

### Stereo-Inertial SLAM
```bash
python3 stereo_imu_slam.py \
    --vocab ./Vocabulary/ORBvoc.txt \
    --config ./config/stereo_imu_ov9732.yaml \
    --left 0 --right 1 \
    --width 640 --height 480 \
    --fps 30 \
    --imu-bus 0 --imu-addr 0x53 \
    --no-display
```

### Stereo Only
```bash
python3 run_slam.py \
    --vocab ./Vocabulary/ORBvoc.txt \
    --config ./config/stereo_ov9732.yaml \
    --left 0 --right 1
```

### Web Server (separate)
```bash
python3 web_server.py
# Then access: http://<jetson-ip>:5000
```

---

## ✅ System Ready!

Bạn có thể chạy:

```bash
# Quick test
python3 imu_reader.py

# Full stereo-inertial SLAM
python3 stereo_imu_slam.py

# Or auto-launch
./launch_imu.sh
```

Enjoy your Visual-Inertial SLAM system! 🚀🎉
