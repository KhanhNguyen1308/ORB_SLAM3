#!/usr/bin/env python3
"""
Check ORB_SLAM3 Installation Status
Verifies all required components are available
"""

import os
import sys
import glob

def check_file(path, description):
    """Check if file exists"""
    exists = os.path.exists(path)
    status = "✓" if exists else "✗"
    print(f"{status} {description}: {path}")
    return exists

def check_directory(path, description, pattern=None):
    """Check directory and optionally search for pattern"""
    exists = os.path.exists(path)
    status = "✓" if exists else "✗"
    print(f"{status} {description}: {path}")
    
    if exists and pattern:
        files = glob.glob(os.path.join(path, pattern))
        if files:
            for f in files[:3]:  # Show first 3
                print(f"    → {os.path.basename(f)}")
            if len(files) > 3:
                print(f"    ... and {len(files)-3} more")
        else:
            print(f"    (no {pattern} files found)")
    
    return exists

def check_python_import(module_names):
    """Try to import Python module"""
    for module_name in module_names:
        try:
            mod = __import__(module_name)
            print(f"✓ Python module '{module_name}' can be imported")
            print(f"    Location: {mod.__file__ if hasattr(mod, '__file__') else 'built-in'}")
            return True, module_name
        except ImportError:
            print(f"✗ Python module '{module_name}' not found")
    return False, None

def main():
    print("="*70)
    print("  ORB_SLAM3 Installation Check")
    print("="*70)
    
    # Get base directory
    base_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"\nBase directory: {base_dir}\n")
    
    # Track overall status
    all_ok = True
    
    # 1. Check ORB_SLAM3 core library
    print("1. ORB_SLAM3 Core Library:")
    print("-" * 70)
    all_ok &= check_file(os.path.join(base_dir, "lib/libORB_SLAM3.so"), 
                         "Core library")
    all_ok &= check_directory(os.path.join(base_dir, "include"), 
                              "Headers", "*.h")
    print()
    
    # 2. Check Third-party libraries
    print("2. Third-party Libraries:")
    print("-" * 70)
    check_file(os.path.join(base_dir, "Thirdparty/DBoW2/lib/libDBoW2.so"), 
               "DBoW2")
    check_file(os.path.join(base_dir, "Thirdparty/g2o/lib/libg2o.so"), 
               "g2o")
    print()
    
    # 3. Check Vocabulary
    print("3. ORB Vocabulary:")
    print("-" * 70)
    vocab_exists = check_file(os.path.join(base_dir, "Vocabulary/ORBvoc.txt"), 
                               "Vocabulary file")
    if not vocab_exists:
        check_file(os.path.join(base_dir, "Vocabulary/ORBvoc.txt.tar.gz"), 
                   "Compressed vocabulary")
    all_ok &= vocab_exists
    print()
    
    # 4. Check Python bindings
    print("4. Python Bindings:")
    print("-" * 70)
    
    # Add search paths
    search_paths = [
        os.path.join(base_dir, "python_bindings/build"),
        os.path.join(base_dir, "build/lib"),
        os.path.join(base_dir, "lib"),
    ]
    
    print("Search paths:")
    so_files = []
    for path in search_paths:
        exists = os.path.exists(path)
        status = "✓" if exists else "✗"
        print(f"  {status} {path}")
        if exists:
            sys.path.insert(0, path)
            # Look for .so files
            so_files.extend(glob.glob(os.path.join(path, "*.so")))
    
    if so_files:
        print("\nFound Python binding libraries:")
        for so in so_files:
            print(f"  → {so}")
    
    print("\nTrying to import Python module:")
    import_ok, module_name = check_python_import(['orbslam3', 'ORB_SLAM3'])
    
    if import_ok:
        print(f"\n✓ Python bindings are working!")
        try:
            mod = __import__(module_name)
            print(f"  Available classes/functions:")
            for attr in dir(mod):
                if not attr.startswith('_'):
                    print(f"    - {attr}")
        except:
            pass
    else:
        print("\n✗ Python bindings not available")
        print("\nTo build Python bindings:")
        print("  cd ~/ORB_SLAM3/python_bindings")
        print("  mkdir -p build && cd build")
        print("  cmake ..")
        print("  make -j4")
        all_ok = False
    print()
    
    # 5. Check configuration
    print("5. Configuration Files:")
    print("-" * 70)
    check_file(os.path.join(base_dir, "config/stereo_ov9732.yaml"), 
               "Camera config")
    print()
    
    # 6. Check examples
    print("6. Example Binaries:")
    print("-" * 70)
    check_directory(os.path.join(base_dir, "Examples/Stereo"), 
                    "Stereo examples")
    example_bins = glob.glob(os.path.join(base_dir, "Examples/Stereo/stereo_*"))
    if example_bins:
        for binary in example_bins[:3]:
            print(f"  → {os.path.basename(binary)}")
    print()
    
    # 7. Check scripts
    print("7. Our Custom Scripts:")
    print("-" * 70)
    check_file(os.path.join(base_dir, "stereo_slam.py"), "Main SLAM script")
    check_file(os.path.join(base_dir, "web_server.py"), "Web server")
    check_file(os.path.join(base_dir, "run_slam.py"), "Launcher script")
    check_file(os.path.join(base_dir, "test_cameras.py"), "Camera test")
    print()
    
    # 8. Python dependencies
    print("8. Python Dependencies:")
    print("-" * 70)
    required_packages = {
        'cv2': 'opencv-python',
        'numpy': 'numpy',
        'flask': 'Flask',
        'yaml': 'pyyaml'
    }
    
    for module, package in required_packages.items():
        try:
            __import__(module)
            print(f"✓ {package} is installed")
        except ImportError:
            print(f"✗ {package} is NOT installed")
            print(f"    Install with: pip3 install {package}")
            all_ok = False
    print()
    
    # Final summary
    print("="*70)
    if all_ok and import_ok:
        print("✓ ✓ ✓  ALL CHECKS PASSED - READY TO RUN!  ✓ ✓ ✓")
        print("\nTo start the system:")
        print("  python3 run_slam.py")
    elif import_ok:
        print("⚠  MOSTLY READY - Some optional components missing")
        print("\nYou can run in full SLAM mode:")
        print("  python3 run_slam.py")
    else:
        print("✗ ✗ ✗  PYTHON BINDINGS NOT AVAILABLE  ✗ ✗ ✗")
        print("\nYou can run in SIMULATION MODE (testing only):")
        print("  python3 run_slam.py")
        print("\nOr build Python bindings first (see instructions above)")
    print("="*70)

if __name__ == '__main__':
    main()
