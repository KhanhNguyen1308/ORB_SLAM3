#!/usr/bin/env python3
"""
Verify ORB_SLAM3 configuration file parsing
"""

import yaml
import sys

def check_config(config_path):
    """Check if config file has all required parameters"""
    
    print("="*70)
    print(f"Checking config: {config_path}")
    print("="*70)
    
    required_params = {
        'Camera': ['type', 'fx', 'fy', 'cx', 'cy', 'k1', 'k2', 'p1', 'p2', 'width', 'height', 'fps', 'RGB'],
        'Camera2': ['fx', 'fy', 'cx', 'cy', 'k1', 'k2', 'p1', 'p2'],
        'Stereo': ['ThDepth', 'b', 'T_c1_c2'],
        'IMU': ['NoiseAcc', 'NoiseGyro', 'AccWalk', 'GyroWalk', 'Frequency'],
        'ORBextractor': ['nFeatures', 'scaleFactor', 'nLevels', 'iniThFAST', 'minThFAST'],
    }
    
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        print("\n✓ Config file loaded successfully\n")
        
        # Check each section
        missing = []
        found = []
        
        for section, params in required_params.items():
            print(f"\n[{section}]")
            for param in params:
                key = f"{section}.{param}"
                if key in config:
                    value = config[key]
                    if isinstance(value, (int, float)):
                        print(f"  ✓ {key}: {value}")
                    elif isinstance(value, str):
                        print(f"  ✓ {key}: '{value}'")
                    else:
                        print(f"  ✓ {key}: [matrix/complex]")
                    found.append(key)
                else:
                    print(f"  ✗ {key}: MISSING")
                    missing.append(key)
        
        # Check special matrices
        print("\n[Special Matrices]")
        matrices = ['Stereo.T_c1_c2', 'Tbc']
        for mat in matrices:
            if mat in config:
                print(f"  ✓ {mat}: defined")
                found.append(mat)
            else:
                print(f"  ✗ {mat}: MISSING")
                missing.append(mat)
        
        # Summary
        print("\n" + "="*70)
        print("SUMMARY")
        print("="*70)
        print(f"Found parameters: {len(found)}")
        print(f"Missing parameters: {len(missing)}")
        
        if missing:
            print("\nMissing required parameters:")
            for m in missing:
                print(f"  - {m}")
            print("\n✗ Config file is INCOMPLETE")
            return False
        else:
            print("\n✓ Config file is COMPLETE")
            return True
    
    except Exception as e:
        print(f"\n✗ Error reading config: {e}")
        return False


if __name__ == '__main__':
    if len(sys.argv) > 1:
        config_path = sys.argv[1]
    else:
        config_path = './config/stereo_imu_ov9732.yaml'
    
    success = check_config(config_path)
    sys.exit(0 if success else 1)
