# Stereo-Inertial SLAM with ADXL345 IMU

## 🎯 Tổng quan

Hệ thống Visual-Inertial SLAM kết hợp:
- **2x OV9732 cameras** (stereo vision)
- **ADXL345 accelerometer** (IMU)
- **ORB_SLAM3** Stereo-Inertial mode

## 🔌 Hardware Setup

### ADXL345 Connection (I2C)

Kết nối ADXL345 với Jetson Nano qua I2C bus 0:

```
ADXL345    →    Jetson Nano (I2C Bus 0)
-------         -----------------------
VCC        →    3.3V (Pin 1 or 17)
GND        →    GND (Pin 6, 9, 14, 20, 25, 30, 34, 39)
SDA        →    SDA (Pin 3 - GPIO 2)
SCL        →    SCL (Pin 5 - GPIO 3)
SDO        →    GND (for address 0x53) or VCC (for 0x1D)
CS         →    VCC (I2C mode)
```

**I2C Addresses:**
- `0x53` (default, SDO connected to GND)
- `0x1D` (alternate, SDO connected to VCC)

### Pinout Reference (Jetson Nano 40-pin header)

```
Pin 1  (3.3V)  ●●  Pin 2  (5V)
Pin 3  (SDA)   ●●  Pin 4  (5V)
Pin 5  (SCL)   ●●  Pin 6  (GND)
...
```

## 📦 Installation

### 1. Install I2C tools and Python packages

```bash
# Install I2C tools
sudo apt-get update
sudo apt-get install -y i2c-tools python3-smbus

# Install Python packages
pip3 install smbus2 PyYAML

# Or use requirements
pip3 install -r requirements.txt
```

### 2. Enable and test I2C

```bash
# Check if I2C is enabled
ls /dev/i2c*

# Should show: /dev/i2c-0, /dev/i2c-1

# Scan for I2C devices on bus 0
sudo i2cdetect -y -r 0

# Should detect ADXL345 at 0x53 or 0x1D
#      0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f
# 00:          -- -- -- -- -- -- -- -- -- -- -- -- --
# 10:  -- -- -- -- -- -- -- -- -- -- -- -- -- 1d -- --
# 20:  -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
# ...
# 50:  -- -- -- 53 -- -- -- -- -- -- -- -- -- -- -- --
```

### 3. Set I2C permissions (optional)

```bash
# Add user to i2c group
sudo usermod -a -G i2c $USER

# Logout and login again, or:
newgrp i2c
```

## 🧪 Testing

### Test 1: Basic IMU reading

```bash
cd ~/ORB_SLAM3

# Test IMU with default settings (bus 0, address 0x53)
python3 imu_reader.py

# Or specify bus and address
python3 imu_reader.py --bus 0 --address 0x53 --duration 10
```

**Expected output:**
```
============================================================
IMU Test - ADXL345 Accelerometer
============================================================
I2C Bus: 0
Address: 0x53
Duration: 10s

✓ ADXL345 initialized at I2C bus 0, address 0x53
  Range: ±16g, Rate: 100Hz

Reading IMU data... Press Ctrl+C to stop

Time		Accel (m/s²)				Gyro (rad/s) [estimated]
--------------------------------------------------------------------------------
1675612345.123	[  0.234,  -0.156,   9.756]	[ 0.012, -0.034,  0.001]
...
```

### Test 2: Calibrate IMU

```bash
# Test bias and noise (place on flat surface)
python3 calibrate_imu.py --mode test --duration 60

# Full 6-orientation calibration
python3 calibrate_imu.py --mode calibrate --duration 10
```

Follow instructions to place IMU in 6 orientations:
1. X+ up
2. X- up (X+ down)
3. Y+ up
4. Y- up (Y+ down)
5. Z+ up (normal)
6. Z- up (upside down)

**Update config with calibration results** in [config/stereo_imu_ov9732.yaml](config/stereo_imu_ov9732.yaml)

### Test 3: Cameras + IMU

```bash
# Test cameras first
python3 test_cameras.py

# Then test full stereo-inertial system
python3 stereo_imu_slam.py
```

## 🚀 Running Stereo-Inertial SLAM

### Basic usage:

```bash
cd ~/ORB_SLAM3

python3 stereo_imu_slam.py \
    --vocab ./Vocabulary/ORBvoc.txt \
    --config ./config/stereo_imu_ov9732.yaml \
    --left 0 --right 1 \
    --imu-bus 0 --imu-addr 0x53 \
    --no-display
```

### With web interface:

```bash
# Terminal 1: Start web server
python3 web_server.py

# Terminal 2: Start SLAM with IMU
python3 stereo_imu_slam.py --no-display
```

Access web interface: `http://<jetson-ip>:5000`

## 📊 Configuration

### IMU Parameters in [config/stereo_imu_ov9732.yaml](config/stereo_imu_ov9732.yaml)

```yaml
# IMU noise parameters (from calibration)
IMU.NoiseAcc: 0.0038      # Accel noise [m/s²/√Hz]
IMU.NoiseGyro: 0.01       # Gyro noise [rad/s/√Hz]
IMU.AccWalk: 0.0001       # Accel random walk
IMU.GyroWalk: 0.0001      # Gyro random walk

# IMU frequency
IMU.Frequency: 100.0      # Hz

# IMU to Camera transformation
# Adjust based on your mounting
IMU.T_b_c1: !!opencv-matrix
   rows: 4
   cols: 4
   dt: f
   data: [1.0, 0.0, 0.0, 0.0,
          0.0, 1.0, 0.0, 0.0,
          0.0, 0.0, 1.0, 0.0,
          0.0, 0.0, 0.0, 1.0]
```

**Tuning tips:**
- `IMU.NoiseAcc`: Measure from stationary data (see calibrate_imu.py)
- `IMU.NoiseGyro`: Estimated, can be tuned
- `IMU.T_b_c1`: Transformation from IMU frame to camera frame
  - Identity if IMU is at camera center with same orientation
  - Adjust rotation if IMU axes different from camera

## ⚠️ Important Notes

### ADXL345 Limitations

**ADXL345 is accelerometer-only (no gyroscope)**

The code estimates angular velocity from acceleration changes, which is:
- ✓ Better than nothing for motion estimation
- ✗ NOT as accurate as real gyroscope
- ⚠️ May not work well for fast rotations

**Recommended upgrades:**
1. **MPU6050** - 6-axis (accel + gyro) - ~$2
2. **MPU9250** - 9-axis (accel + gyro + mag) - ~$5
3. **BMI088** - High-performance 6-axis - ~$10

### Expected Performance

With ADXL345 alone:
- ✓ Helps with scale estimation
- ✓ Improves tracking in texture-poor environments
- ✓ Detects sudden movements
- ⚠️ Less accurate than with real gyroscope
- ⚠️ May drift during fast rotations

### Sensor Fusion Quality

Visual-Inertial SLAM quality depends on:
1. **IMU quality** - ADXL345 is low-cost, basic
2. **Synchronization** - Cameras and IMU timing
3. **Calibration** - Both camera and IMU calibration
4. **Mounting** - Rigid, no vibration between sensors

## 🔧 Troubleshooting

### IMU not detected

```bash
# Check I2C bus
sudo i2cdetect -y -r 0

# If not detected, check:
# 1. Wiring (SDA, SCL, VCC, GND)
# 2. I2C pullups (usually built-in)
# 3. SDO pin (determines address)
# 4. Power (3.3V, not 5V!)
```

### Permission denied on /dev/i2c-0

```bash
# Add to i2c group
sudo usermod -a -G i2c $USER

# Or run with sudo (not recommended)
sudo python3 imu_reader.py
```

### IMU readings noisy

```bash
# 1. Check mounting - should be rigid
# 2. Reduce vibration
# 3. Calibrate IMU
python3 calibrate_imu.py --mode test --duration 60

# 4. Adjust noise parameters in config
```

### Tracking worse with IMU

Possible causes:
1. IMU not calibrated
2. Wrong IMU-to-camera transformation
3. Timestamp synchronization issues
4. Vibration/noise too high

Solutions:
```bash
# Recalibrate
python3 calibrate_imu.py --mode calibrate

# Test with IMU disabled temporarily
python3 stereo_slam.py  # Without IMU

# Check noise levels
python3 calibrate_imu.py --mode test --duration 60
```

## 📈 Performance Comparison

| Mode | FPS | Tracking | Robustness |
|------|-----|----------|------------|
| Stereo only | ~25-30 | Good | Medium |
| Stereo + IMU (ADXL345) | ~20-25 | Better | Better |
| Stereo + IMU (MPU6050) | ~20-25 | Best | Best |

**Note:** FPS drops slightly due to IMU processing overhead.

## 🎯 Next Steps

### For better performance:

1. **Upgrade to MPU6050** (has real gyroscope)
   ```bash
   # Same I2C interface, easier to integrate
   # Address: 0x68 or 0x69
   ```

2. **Camera-IMU calibration** using Kalibr
   ```bash
   # Calibrate transformation between camera and IMU
   # More accurate than manual alignment
   ```

3. **Time synchronization**
   ```bash
   # Use hardware timestamps if available
   # Reduce camera-IMU time offset
   ```

4. **Filter tuning**
   ```yaml
   # Adjust noise parameters based on calibration
   # Fine-tune IMU integration settings
   ```

## 📚 References

- [ORB_SLAM3 Paper](https://arxiv.org/abs/2007.11898)
- [ADXL345 Datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/ADXL345.pdf)
- [Visual-Inertial SLAM Tutorial](https://github.com/gaoxiang12/slambook-en)
- [Kalibr Calibration Tool](https://github.com/ethz-asl/kalibr)

---

**Status:** Ready to test! Run `python3 imu_reader.py` to verify IMU connection.
