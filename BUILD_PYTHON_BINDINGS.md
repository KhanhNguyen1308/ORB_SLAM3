# Build Python Bindings for ORB_SLAM3

## 🎯 Mục tiêu
Build Python bindings để sử dụng ORB_SLAM3 từ Python thay vì C++.

## ✅ Kiểm tra trước khi build

```bash
# 1. Check installation status
cd ~/ORB_SLAM3
python3 check_installation.py

# 2. Check if Python bindings folder exists
ls -la python_bindings/
```

## 📋 Prerequisites

```bash
# Install Python development headers
sudo apt-get install -y python3-dev python3-pip

# Install pybind11
pip3 install pybind11

# Or install from source
cd ~
git clone https://github.com/pybind/pybind11.git
cd pybind11
mkdir build && cd build
cmake ..
sudo make install
```

## 🔨 Build Python Bindings

### Option 1: Using existing python_bindings folder (if available)

```bash
cd ~/ORB_SLAM3/python_bindings
mkdir -p build
cd build
cmake .. -DPYTHON_EXECUTABLE=$(which python3)
make -j4
```

### Option 2: Manual build (if no python_bindings folder)

Tạo file `~/ORB_SLAM3/python_bindings/CMakeLists.txt`:

```cmake
cmake_minimum_required(VERSION 3.5)
project(orbslam3_python)

set(CMAKE_CXX_STANDARD 14)

# Find Python
find_package(PythonLibs 3 REQUIRED)
find_package(pybind11 REQUIRED)

# Find ORB_SLAM3
set(ORB_SLAM3_ROOT_DIR ${CMAKE_CURRENT_SOURCE_DIR}/..)
include_directories(
    ${ORB_SLAM3_ROOT_DIR}/include
    ${ORB_SLAM3_ROOT_DIR}/include/CameraModels
    ${ORB_SLAM3_ROOT_DIR}
    ${ORB_SLAM3_ROOT_DIR}/Thirdparty/Sophus
)

# Find OpenCV
find_package(OpenCV REQUIRED)
include_directories(${OpenCV_INCLUDE_DIRS})

# Find Eigen3
find_package(Eigen3 REQUIRED)
include_directories(${EIGEN3_INCLUDE_DIR})

# Find Pangolin
find_package(Pangolin REQUIRED)
include_directories(${Pangolin_INCLUDE_DIRS})

# Create Python module
pybind11_add_module(orbslam3 
    src/orbslam3_python.cpp
)

target_link_libraries(orbslam3 PRIVATE
    ${ORB_SLAM3_ROOT_DIR}/lib/libORB_SLAM3.so
    ${OpenCV_LIBS}
    ${Pangolin_LIBRARIES}
    ${ORB_SLAM3_ROOT_DIR}/Thirdparty/DBoW2/lib/libDBoW2.so
    ${ORB_SLAM3_ROOT_DIR}/Thirdparty/g2o/lib/libg2o.so
)
```

Tạo file `~/ORB_SLAM3/python_bindings/src/orbslam3_python.cpp`:

```cpp
#include <pybind11/pybind11.h>
#include <pybind11/numpy.h>
#include <pybind11/stl.h>

#include "System.h"
#include "Frame.h"
#include "Map.h"
#include "Tracking.h"

namespace py = pybind11;

PYBIND11_MODULE(orbslam3, m) {
    m.doc() = "ORB_SLAM3 Python Bindings";
    
    // Sensor type enum
    py::enum_<ORB_SLAM3::System::eSensor>(m, "Sensor")
        .value("MONOCULAR", ORB_SLAM3::System::MONOCULAR)
        .value("STEREO", ORB_SLAM3::System::STEREO)
        .value("RGBD", ORB_SLAM3::System::RGBD)
        .value("IMU_MONOCULAR", ORB_SLAM3::System::IMU_MONOCULAR)
        .value("IMU_STEREO", ORB_SLAM3::System::IMU_STEREO)
        .export_values();
    
    // System class
    py::class_<ORB_SLAM3::System>(m, "System")
        .def(py::init<const std::string&, const std::string&, 
                      ORB_SLAM3::System::eSensor, bool>(),
             py::arg("vocab_file"),
             py::arg("settings_file"),
             py::arg("sensor"),
             py::arg("use_viewer") = true)
        .def("TrackStereo", 
             [](ORB_SLAM3::System& self, 
                py::array_t<unsigned char> left,
                py::array_t<unsigned char> right,
                double timestamp) {
                 
                 py::buffer_info left_buf = left.request();
                 py::buffer_info right_buf = right.request();
                 
                 cv::Mat left_mat(left_buf.shape[0], left_buf.shape[1], 
                                 CV_8UC1, left_buf.ptr);
                 cv::Mat right_mat(right_buf.shape[0], right_buf.shape[1], 
                                  CV_8UC1, right_buf.ptr);
                 
                 Sophus::SE3f pose = self.TrackStereo(left_mat, right_mat, timestamp);
                 
                 // Convert pose to numpy array
                 Eigen::Matrix4f pose_mat = pose.matrix();
                 py::array_t<float> result({4, 4});
                 auto r = result.mutable_unchecked<2>();
                 for (int i = 0; i < 4; i++)
                     for (int j = 0; j < 4; j++)
                         r(i, j) = pose_mat(i, j);
                 
                 return result;
             },
             py::arg("left_image"),
             py::arg("right_image"),
             py::arg("timestamp"))
        .def("Shutdown", &ORB_SLAM3::System::Shutdown)
        .def("SaveTrajectoryTUM", &ORB_SLAM3::System::SaveTrajectoryTUM)
        .def("SaveKeyFrameTrajectoryTUM", &ORB_SLAM3::System::SaveKeyFrameTrajectoryTUM);
}
```

## 🏗️ Build Process

```bash
cd ~/ORB_SLAM3/python_bindings
mkdir -p build
cd build

# Configure
cmake .. \
    -DPYTHON_EXECUTABLE=$(which python3) \
    -DPYTHON_INCLUDE_DIR=$(python3 -c "from distutils.sysconfig import get_python_inc; print(get_python_inc())") \
    -DPYTHON_LIBRARY=$(python3 -c "import distutils.sysconfig as sysconfig; import os; print(os.path.join(sysconfig.get_config_var('LIBDIR'), sysconfig.get_config_var('LDLIBRARY')))")

# Build
make -j4

# Check output
ls -lh *.so
```

## ✅ Verify Installation

```bash
# Test import
python3 -c "import sys; sys.path.insert(0, '/home/jetson/ORB_SLAM3/python_bindings/build'); import orbslam3; print('SUCCESS!')"

# Or use our check script
cd ~/ORB_SLAM3
python3 check_installation.py
```

## 🧪 Quick Test

```python
#!/usr/bin/env python3
import sys
sys.path.insert(0, '/home/jetson/ORB_SLAM3/python_bindings/build')

import orbslam3
import numpy as np

print("Testing ORB_SLAM3 Python Bindings...")
print(f"Available: {dir(orbslam3)}")

# Create system (without actually running)
try:
    slam = orbslam3.System(
        "/home/jetson/ORB_SLAM3/Vocabulary/ORBvoc.txt",
        "/home/jetson/ORB_SLAM3/config/stereo_ov9732.yaml",
        orbslam3.Sensor.STEREO
    )
    print("✓ System initialized successfully!")
    slam.Shutdown()
except Exception as e:
    print(f"✗ Error: {e}")
```

## 🐛 Troubleshooting

### Error: "pybind11 not found"
```bash
pip3 install pybind11
# or
sudo apt-get install pybind11-dev
```

### Error: "Python.h not found"
```bash
sudo apt-get install python3-dev
```

### Error: "libORB_SLAM3.so not found"
```bash
# Make sure ORB_SLAM3 core is built first
cd ~/ORB_SLAM3
./build.sh
```

### Error: Import fails with "undefined symbol"
```bash
# Check dependencies
ldd python_bindings/build/orbslam3*.so

# Make sure all paths are correct
export LD_LIBRARY_PATH=$LD_LIBRARY_PATH:~/ORB_SLAM3/lib:~/ORB_SLAM3/Thirdparty/DBoW2/lib:~/ORB_SLAM3/Thirdparty/g2o/lib
```

### Module name mismatch
The module might be named `orbslam3` or `ORB_SLAM3` depending on build. Our scripts check both:
```python
try:
    import orbslam3
except ImportError:
    import ORB_SLAM3 as orbslam3
```

## 📝 Alternative: Use existing Python bindings projects

Nếu build từ scratch khó, có thể dùng các projects có sẵn:

1. **ORB_SLAM3_ROS_Python** (recommended for ROS users)
   ```bash
   git clone https://github.com/thien94/orb_slam3_ros.git
   ```

2. **ORB_SLAM3-PythonBindings**
   ```bash
   git clone https://github.com/jskinn/ORB_SLAM3-PythonBindings.git
   ```

3. **orbslam3_python** (simplest)
   ```bash
   git clone https://github.com/goktug97/orbslam3_python.git
   cd orbslam3_python
   pip3 install .
   ```

## ✅ Final Check

Sau khi build xong:

```bash
cd ~/ORB_SLAM3
python3 check_installation.py
```

Nếu thấy:
```
✓ ✓ ✓  ALL CHECKS PASSED - READY TO RUN!  ✓ ✓ ✓
```

Thì có thể chạy:
```bash
python3 run_slam.py
```

Và sẽ thấy "Real SLAM tracking enabled" thay vì "SIMULATION MODE"!
