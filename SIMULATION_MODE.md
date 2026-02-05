# 🚀 Simulation Mode - Testing without ORB_SLAM3

Hiện tại bạn đang chạy trong **SIMULATION MODE** vì chưa có ORB_SLAM3 được build.

## ✅ Những gì hoạt động trong Simulation Mode:

1. **Camera Capture** - Thu hình từ 2 camera OV9732 ✓
2. **Feature Detection** - Phát hiện features bằng OpenCV ✓
3. **Stereo Matching** - Tính depth map từ stereo disparity ✓
4. **Web Interface** - Hiển thị video streams real-time ✓
5. **Simulated Tracking** - Fake camera movement cho testing ✓

## ❌ Những gì KHÔNG hoạt động:

1. **Real SLAM** - Không có tracking thật
2. **Map Building** - Không xây dựng 3D map
3. **Loop Closure** - Không có
4. **Relocalization** - Không có

## 🎯 Cấu hình hiện tại:

```yaml
Baseline: 10cm (0.10m)
Focal Length: 489 pixels
Resolution: 640x480
FPS: 30
```

## 🧪 Testing Script

### 1. Test cameras trước:
```bash
python3 test_cameras.py
```

Kiểm tra:
- ✓ Cả 2 cameras hoạt động
- ✓ Resolution đúng
- ✓ Không bị blur/distortion
- ✓ 2 cameras synchronize tốt

### 2. Chạy SLAM simulation:
```bash
python3 run_slam.py
```

### 3. Truy cập web interface:
```
http://192.168.2.13:5000
```

## 📊 Web Interface Features

Giao diện hiện 3 views:
1. **Tracked View** - Features được detect và track
2. **Stereo Input** - Raw input từ cả 2 cameras
3. **Depth Map** - Disparity map (màu sắc = độ sâu)

**Depth Map Color Coding:**
- 🔴 Red = Gần (close)
- 🟡 Yellow/Green = Medium distance
- 🔵 Blue = Xa (far)
- ⚫ Black = No depth info

## 🔧 Tuning Disparity Parameters

Nếu depth map không tốt, chỉnh trong [stereo_slam.py](stereo_slam.py#L88):

```python
# Line 88
stereo = cv2.StereoBM_create(
    numDisparities=64,  # Tăng lên 96 hoặc 128 cho range xa hơn
    blockSize=15        # Giảm xuống 11 cho detail, tăng lên 21 cho smooth
)
```

**numDisparities:**
- 64 = depth range nhỏ, nhanh
- 96 = depth range vừa
- 128 = depth range lớn, chậm hơn

**blockSize:**
- 11 = Chi tiết cao, nhiễu
- 15 = Balance (default)
- 21 = Smooth, ít detail

## 📈 Performance Tips

### Để tăng FPS:
```bash
# 1. Giảm resolution
python3 run_slam.py --width 320 --height 240

# 2. Set Jetson max performance
sudo nvpmodel -m 0
sudo jetson_clocks

# 3. Giảm features
# Edit config/stereo_ov9732.yaml:
# ORBextractor.nFeatures: 600
```

### Để cải thiện depth quality:
- Đảm bảo đủ ánh sáng
- Camera phải cố định, không rung
- Scene phải có texture (không phải tường trắng)
- 2 cameras phải aligned tốt (horizontal baseline)

## 🛠️ Để enable Full SLAM:

### Bước 1: Cài dependencies
```bash
sudo apt-get install -y \
    libglew-dev \
    libpython3-dev \
    libopencv-dev \
    libeigen3-dev \
    libboost-all-dev

# Install Pangolin
cd ~
git clone https://github.com/stevenlovegrove/Pangolin.git
cd Pangolin
mkdir build && cd build
cmake ..
make -j4
sudo make install
```

### Bước 2: Build ORB_SLAM3
```bash
cd ~
git clone https://github.com/UZ-SLAMLab/ORB_SLAM3.git
cd ORB_SLAM3
chmod +x build.sh
./build.sh

# Build Python bindings
cd build
cmake .. -DPYTHON_EXECUTABLE=/usr/bin/python3
make -j4
```

### Bước 3: Download Vocabulary
```bash
cd ~/ORB_SLAM3
# Download vocabulary file (large file ~90MB)
wget https://github.com/UZ-SLAMLab/ORB_SLAM3/raw/master/Vocabulary/ORBvoc.txt.tar.gz
tar -xf ORBvoc.txt.tar.gz -C Vocabulary/
```

### Bước 4: Copy scripts
```bash
# Copy all scripts to ORB_SLAM3 directory
cp -r /path/to/scripts/* ~/ORB_SLAM3/
```

### Bước 5: Chạy với full SLAM
```bash
cd ~/ORB_SLAM3
python3 run_slam.py
```

## 📝 Current Status Checklist

- [x] Camera capture working
- [x] Feature detection working
- [x] Disparity/depth estimation working
- [x] Web interface working
- [x] Camera parameters configured (10cm baseline, 489 focal)
- [ ] ORB_SLAM3 built
- [ ] Vocabulary file downloaded
- [ ] Full SLAM tracking
- [ ] Camera calibration done

## 🆘 Troubleshooting

### Không thấy depth map
- Check if cameras aligned horizontally
- Increase lighting
- Adjust numDisparities và blockSize

### FPS quá thấp
- Giảm resolution
- Tắt depth computation (comment out line trong stereo_slam.py)
- Enable Jetson performance mode

### Web interface không connect
```bash
# Check server running
netstat -tulpn | grep 5000

# Check firewall
sudo ufw allow 5000

# Test local
curl http://localhost:5000/health
```

### Features không detect
- Tăng ánh sáng
- Thêm texture vào scene
- Adjust quality threshold

---

**Note:** Simulation mode chỉ dùng để test hardware. Để có real SLAM tracking, bạn cần build ORB_SLAM3 đầy đủ.
