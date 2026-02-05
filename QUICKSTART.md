# Quick Start Guide - ORB_SLAM3 on Jetson Nano

## 🚀 Bắt đầu nhanh (Quick Start)

### Mode 1: Stereo Only (2 cameras)
```bash
python3 run_slam.py
```

### Mode 2: Stereo + IMU (2 cameras + ADXL345)
```bash
python3 stereo_imu_slam.py
```

## 🎯 Chọn mode phù hợp

| Mode | Hardware | Accuracy | Setup Difficulty |
|------|----------|----------|------------------|
| **Stereo Only** | 2 cameras | Good | Easy ⭐ |
| **Stereo + IMU** | 2 cameras + IMU | Better | Medium ⭐⭐ |

## 1️⃣ Setup cho Stereo Only

### 1. Kiểm tra thiết bị
```bash
# Kiểm tra cameras
ls -l /dev/video*

# Test camera
v4l2-ctl --list-devices
```

### 2. Cài đặt dependencies
```bash
pip3 install -r requirements.txt
```

### 3. Hiệu chỉnh camera (QUAN TRỌNG!)
```bash
# Bước 1: Chụp ảnh calibration
python3 calibrate_stereo.py --mode capture --left 0 --right 1

# Bước 2: Tính toán calibration
python3 calibrate_stereo.py --mode calibrate

# Bước 3: Cập nhật config/stereo_ov9732.yaml với kết quả
```

### 4. Chạy hệ thống
```bash
# Cách 1: Script tích hợp (recommended)
python3 run_slam.py

# Cách 2: Bash script
chmod +x launch.sh
./launch.sh

# Cách 3: Manual (2 terminals)
# Terminal 1:
python3 web_server.py

# Terminal 2:
python3 stereo_slam.py --no-display
```

### 5. Truy cập web interface
```
http://<jetson-ip>:5000
```

## 2️⃣ Setup cho Stereo + IMU

### 1. Kết nối ADXL345 IMU
```bash
# Kết nối qua I2C bus 0:
# ADXL345 VCC → Jetson 3.3V (Pin 1)
# ADXL345 GND → Jetson GND (Pin 6)
# ADXL345 SDA → Jetson SDA (Pin 3)
# ADXL345 SCL → Jetson SCL (Pin 5)
📋 Checklist cho Stereo + IMU

- [ ] IMU ADXL345 đã kết nối đúng (I2C bus 0)
- [ ] I2C tools installed: `sudo apt-get install i2c-tools`
- [ ] IMU được detect: `sudo i2cdetect -y -r 0` (thấy 0x53)
- [ ] Python packages: `pip3 install smbus2 PyYAML`
- [ ] IMU test pass: `python3 imu_reader.py`
- [ ] IMU calibration done: `python3 calibrate_imu.py --mode test`
- [ ] Config file: `config/stereo_imu_ov9732.yaml`
- [ ] Tất cả checklist của Stereo Only ✓

## 
# Kiểm tra I2C
sudo i2cdetect -y -r 0
# Should show device at 0x53
```

### 2. Cài đặt IMU dependencies
```bash
pip3 install smbus2 PyYAML
```

### 3. Test IMU
```bash
python3 imu_reader.py --bus 0 --address 0x53 --duration 10
```

### 4. Calibrate IMU (recommended)
```bash
python3 calibrate_imu.py --mode test --duration 60
```

### 5. Chạy Stereo-Inertial SLAM
```bash
python3 stereo_imu_slam.py \
    --config ./config/stereo_imu_ov9732.yaml \
    --imu-bus 0 --imu-addr 0x53
```

Chi tiết: [IMU_SETUP.md](IMU_SETUP.md)

---

## 📋 Checklist trước khi chạy (Stereo Only)

- [ ] ORB_SLAM3 đã được build thành công(stereo only) |
| `stereo_imu_slam.py` | Stereo-Inertial SLAM (với IMU) |
| `stereo_slam.py` | SLAM engine với camera capture |
| `imu_reader.py` | IMU driver cho ADXL345 |
| `web_server.py` | Flask web server |
| `test_cameras.py` | Test cameras |
| `calibrate_stereo.py` | Camera calibration tool |
| `calibrate_imu.py` | IMU calibration tool |
| `config/stereo_ov9732.yaml` | Camera config (stereo only) |
| `config/stereo_imu_ov9732.yaml` | Camera + IMU configments.txt`
- [ ] Jetson Nano ở performance mode: `sudo nvpmodel -m 0 && sudo jetson_clocks`

## 🎯 Các file quan trọng

| File | Mô tả |
|------|-------|
| `run_slam.py` | Script chính chạy SLAM + Web server |
| `stereo_slam.py` | SLAM engine với camera capture |
| `web_server.py` | Flask web server |
| `calibrate_stereo.py` | Camera calibration tool |
| `config/stereo_ov9732.yaml` | Camera config + SLAM parameters |
| `launch.sh` | Bash script khởi động |

## ⚠️ Troubleshooting nhanh

### Camera không hoạt động
```bash
# Check permissions
sudo usermod -a -G video $USER
# Logout and login again

# Test camera
python3 -c "import cv2; cap = cv2.VideoCapture(0); print('OK' if cap.read()[0] else 'FAIL')"
```

### SLAM tracking không ổn định
1. Kiểm tra lighting (cần đủ ánh sáng)
2. Di chuyển camera chậm hơn
3. Đảm bảo có texture trong scene (không phải tường trắng)
4. Giảm số features trong config:
   ```yaml
   ORBextractor.nFeatures: 600
   ```

### FPS thấp
```bash
# Set Jetson to max performance
sudo nvpmodel -m 0
sudo jetson_clocks

# Giảm resolution
python3 run_slam.py --width 320 --height 240
```

### Web interface không kết nối
```bash
# Check firewall
sudo ufw allow 5000

# Check server running
netstat -tulpn | grep 5000

# Use correct IP
hostname -I
```

## 📞 Parameters thường dùng

```bash
# Chạy với custom parameters
python3 run_slam.py \
    --left 0 \
    --right 1 \
    --width 640 \
    --height 480 \
    --fps 30 \
    --port 5000 \
    --vocab ./Vocabulary/ORBvoc.txt \
    --config ./config/stereo_ov9732.yaml
```

## 🔧 Tuning tips

### Для улучшения tracking:
- Tăng ánh sáng môi trường
- Giảm `ORBextractor.iniThFAST` xuống 15-18
- Tăng `ORBextractor.nFeatures` lên 1200-1500

### Để tăng performance:
- Giảm resolution xuống 320x240
- Giảm `ORBextractor.nFeatures` xuống 600-800
- Chạy Jetson ở max performance mode

## 📚 Đọc thêm

Chi tiết đầy đủ trong [README.md](README.md)

---
**Note:** Đảm bảo calibrate camera cẩn thận để có kết quả tracking tốt nhất!
