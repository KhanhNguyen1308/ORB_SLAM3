# ORB_SLAM3 Stereo SLAM trên Jetson Nano với OV9732 Cameras

Hệ thống Visual SLAM sử dụng 2 camera USB OV9732 và hiển thị kết quả qua giao diện web (headless mode).

## 📋 Yêu cầu hệ thống

### Phần cứng
- **Jetson Nano** (4GB recommended)
- **2x OV9732 USB Cameras** 
- **Camera mount/rig** (để giữ 2 camera cố định, song song)
- **Baseline:** ~10-15cm giữa 2 camera (đo chính xác)

### Phần mềm
- Ubuntu 18.04/20.04 (JetPack)
- Python 3.6+
- OpenCV 4.x with CUDA support
- ORB_SLAM3 compiled với Python bindings

## 🚀 Cài đặt

### Bước 1: Cài đặt dependencies

```bash
# Update system
sudo apt-get update
sudo apt-get upgrade

# Install build tools
sudo apt-get install -y \
    build-essential \
    cmake \
    git \
    wget \
    unzip \
    pkg-config \
    python3-dev \
    python3-pip

# Install Python packages
pip3 install -r requirements.txt

# Install additional tools
sudo apt-get install -y \
    libglew-dev \
    libpython3-dev \
    libopencv-dev \
    libeigen3-dev \
    libboost-all-dev
```

### Bước 2: Cài đặt Pangolin (for visualization)

```bash
cd ~
git clone https://github.com/stevenlovegrove/Pangolin.git
cd Pangolin
mkdir build && cd build
cmake ..
make -j4
sudo make install
```

### Bước 3: Biên dịch ORB_SLAM3

```bash
# Clone ORB_SLAM3
cd ~
git clone https://github.com/UZ-SLAMLab/ORB_SLAM3.git
cd ORB_SLAM3

# Build
chmod +x build.sh
./build.sh

# Build Python bindings (optional but recommended)
cd build
cmake .. -DPYTHON_EXECUTABLE=/usr/bin/python3
make -j4
```

### Bước 4: Download ORB Vocabulary

```bash
cd ~/ORB_SLAM3
# Vocabulary file should be in Vocabulary/ORBvoc.txt
# If not present, download from:
wget https://github.com/UZ-SLAMLab/ORB_SLAM3/raw/master/Vocabulary/ORBvoc.txt.tar.gz
tar -xf ORBvoc.txt.tar.gz -C Vocabulary/
```

### Bước 5: Setup script này

```bash
# Copy files to ORB_SLAM3 directory
cd ~/ORB_SLAM3
# Copy: stereo_slam.py, web_server.py, config/, templates/

# Make launch script executable
chmod +x launch.sh
```

## 📷 Hiệu chỉnh Camera (Camera Calibration)

**QUAN TRỌNG:** Bạn phải hiệu chỉnh camera để có kết quả chính xác!

### Bước 1: Chuẩn bị

1. In checkerboard pattern (9x6 hoặc 8x6 squares, kích thước 25mm mỗi square)
2. Dán lên bề mặt phẳng, cứng

### Bước 2: Thu thập ảnh calibration

```bash
# Chạy script capture (tạo script riêng hoặc dùng OpenCV)
python3 calibrate_stereo.py --capture \
    --left 0 --right 1 \
    --pattern 9x6 --square-size 0.025
```

Chụp 20-30 ảnh với checkerboard ở các góc độ và vị trí khác nhau.

### Bước 3: Tính toán calibration parameters

```bash
python3 calibrate_stereo.py --calibrate \
    --pattern 9x6 --square-size 0.025
```

### Bước 4: Cập nhật config file

Cập nhật `config/stereo_ov9732.yaml` với các giá trị:
- `Camera1.fx, fy, cx, cy` (intrinsics camera trái)
- `Camera2.fx, fy, cx, cy` (intrinsics camera phải)
- `Camera1.k1, k2, p1, p2, k3` (distortion coefficients)
- `Camera2.k1, k2, p1, p2, k3`
- `Stereo.b` (baseline giữa 2 camera, đơn vị: mét)
- `Stereo.T_c1_c2` (transformation matrix từ camera 1 đến camera 2)

## 🎮 Sử dụng

### Phương pháp 1: Dùng launch script (recommended)

```bash
cd ~/ORB_SLAM3
./launch.sh
```

### Phương pháp 2: Chạy manual

```bash
# Terminal 1: Start web server
python3 web_server.py

# Terminal 2: Start SLAM
python3 stereo_slam.py \
    --vocab ./Vocabulary/ORBvoc.txt \
    --config ./config/stereo_ov9732.yaml \
    --left 0 --right 1 \
    --no-display
```

### Truy cập giao diện web

1. Tìm IP của Jetson Nano:
   ```bash
   hostname -I
   ```

2. Mở browser trên máy tính khác trong cùng mạng:
   ```
   http://<jetson-ip>:5000
   ```

## 📊 Giao diện Web

Giao diện hiển thị:
- **Tracked View:** Ảnh với features được detect và track
- **Stereo Input:** Ảnh từ cả 2 camera
- **Status Bar:** FPS, số features, trạng thái tracking
- **Position:** Vị trí camera ước tính (X, Y, Z)

## 🔧 Tuning Parameters

### Nếu tracking không ổn định:

1. **Giảm ORB features:**
   ```yaml
   ORBextractor.nFeatures: 800  # từ 1000
   ```

2. **Điều chỉnh FAST threshold:**
   ```yaml
   ORBextractor.iniThFAST: 15  # từ 20
   ORBextractor.minThFAST: 5   # từ 7
   ```

3. **Kiểm tra lighting:** Đảm bảo ánh sáng đủ, tránh backlight

### Nếu FPS thấp (< 10 FPS):

1. Giảm resolution:
   ```bash
   python3 stereo_slam.py --width 320 --height 240
   ```

2. Giảm số features:
   ```yaml
   ORBextractor.nFeatures: 600
   ```

3. Tối ưu Jetson:
   ```bash
   # Set to maximum performance
   sudo nvpmodel -m 0
   sudo jetson_clocks
   ```

## 📁 Cấu trúc Project

```
ORB_SLAM3/
├── stereo_slam.py           # Script chính chạy SLAM
├── web_server.py             # Flask web server
├── launch.sh                 # Script khởi động
├── requirements.txt          # Python dependencies
├── config/
│   └── stereo_ov9732.yaml   # Camera config + SLAM params
├── templates/
│   └── index.html           # Web interface
├── Vocabulary/
│   └── ORBvoc.txt           # ORB vocabulary
└── build/                   # ORB_SLAM3 compiled files
```

## ⚙️ Command Line Options

```bash
python3 stereo_slam.py --help

Options:
  --vocab PATH         Path to ORB vocabulary [default: ./Vocabulary/ORBvoc.txt]
  --config PATH        Path to config file [default: ./config/stereo_ov9732.yaml]
  --left ID            Left camera device ID [default: 0]
  --right ID           Right camera device ID [default: 1]
  --width WIDTH        Camera width [default: 640]
  --height HEIGHT      Camera height [default: 480]
  --fps FPS            Camera FPS [default: 30]
  --no-display         Disable local display (headless mode)
```

## 🐛 Troubleshooting

### Camera không mở được

```bash
# Kiểm tra camera devices
ls -l /dev/video*

# Test camera với v4l2
v4l2-ctl --list-devices

# Test với OpenCV
python3 -c "import cv2; print(cv2.VideoCapture(0).read())"
```

### ORB_SLAM3 không khởi động

- Kiểm tra vocabulary file tồn tại
- Kiểm tra config file format (YAML syntax)
- Kiểm tra Python bindings được build

### Web interface không kết nối được

```bash
# Check if server is running
netstat -tulpn | grep 5000

# Check firewall
sudo ufw allow 5000
```

### Tracking bị lost liên tục

- Kiểm tra calibration parameters
- Đảm bảo 2 camera được mount cứng, không rung
- Kiểm tra lighting conditions
- Di chuyển camera chậm hơn
- Thêm texture vào scene (tránh tường trắng trơn)

## 📚 Tài liệu tham khảo

- [ORB_SLAM3 Paper](https://arxiv.org/abs/2007.11898)
- [ORB_SLAM3 GitHub](https://github.com/UZ-SLAMLab/ORB_SLAM3)
- [OpenCV Camera Calibration](https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html)
- [Jetson Nano Guide](https://developer.nvidia.com/embedded/learn/get-started-jetson-nano-devkit)

## 📝 Notes

- Baseline (khoảng cách giữa 2 camera) ảnh hưởng trực tiếp đến depth accuracy
- Baseline lớn hơn = depth range lớn hơn nhưng minimum distance cũng lớn hơn
- Recommended baseline: 10-15cm cho indoor navigation
- Đảm bảo 2 camera được đồng bộ thời gian tốt
- Sử dụng USB 3.0 nếu có thể để giảm latency

## 🤝 Contributing

Nếu có cải thiện hoặc bug fixes, welcome pull requests!

## 📄 License

Tuân theo license của ORB_SLAM3 (GPLv3)
