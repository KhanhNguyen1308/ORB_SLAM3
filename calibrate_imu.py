#!/usr/bin/env python3
"""
Calibrate ADXL345 IMU - Accelerometer bias and scale calibration
"""

import time
import numpy as np
from imu_reader import IMUReader, ADXL345
import argparse


def calibrate_accelerometer(imu_reader, duration=10, num_orientations=6):
    """
    Calibrate accelerometer bias and scale
    
    User needs to place IMU in 6 different orientations:
    1. +X up
    2. +X down
    3. +Y up
    4. +Y down
    5. +Z up (normal position)
    6. +Z down (upside down)
    """
    print("="*70)
    print("  ADXL345 Accelerometer Calibration")
    print("="*70)
    print("\nThis calibration requires placing the IMU in 6 orientations.")
    print("Each orientation should be held steady for a few seconds.")
    print()
    
    orientations = [
        ("X+ axis pointing UP", np.array([1, 0, 0])),
        ("X- axis pointing UP (X+ down)", np.array([-1, 0, 0])),
        ("Y+ axis pointing UP", np.array([0, 1, 0])),
        ("Y- axis pointing UP (Y+ down)", np.array([0, -1, 0])),
        ("Z+ axis pointing UP (normal)", np.array([0, 0, 1])),
        ("Z- axis pointing UP (upside down)", np.array([0, 0, -1])),
    ]
    
    measurements = []
    
    for i, (description, expected) in enumerate(orientations, 1):
        print(f"\n[{i}/{num_orientations}] Place IMU: {description}")
        input("Press Enter when ready...")
        
        print(f"Collecting data for {duration} seconds...")
        samples = []
        start_time = time.time()
        
        while time.time() - start_time < duration:
            accel, _, timestamp = imu_reader.get_latest()
            if accel is not None:
                samples.append(accel)
            time.sleep(0.01)
        
        if len(samples) < 10:
            print("ERROR: Not enough samples collected!")
            return None
        
        # Calculate mean
        mean_accel = np.mean(samples, axis=0)
        std_accel = np.std(samples, axis=0)
        
        print(f"  Mean: [{mean_accel[0]:.3f}, {mean_accel[1]:.3f}, {mean_accel[2]:.3f}] m/s²")
        print(f"  Std:  [{std_accel[0]:.3f}, {std_accel[1]:.3f}, {std_accel[2]:.3f}] m/s²")
        
        measurements.append({
            'orientation': description,
            'expected': expected,
            'measured': mean_accel,
            'std': std_accel
        })
    
    # Calculate calibration parameters
    print("\n" + "="*70)
    print("Calculating calibration parameters...")
    print("="*70)
    
    # Collect all measurements
    measured = np.array([m['measured'] for m in measurements])
    expected = np.array([m['expected'] * 9.81 for m in measurements])  # Expected in m/s²
    
    # Simple linear calibration: accel_calibrated = scale * accel_raw + bias
    # We'll use least squares to find scale and bias
    
    # For bias: average of all measurements should be close to gravity direction
    bias = np.mean(measured, axis=0) - np.mean(expected, axis=0)
    
    # For scale: compare magnitude
    measured_norms = np.linalg.norm(measured, axis=1)
    expected_norms = np.linalg.norm(expected, axis=1)
    scale = np.mean(expected_norms / measured_norms)
    
    print(f"\nCalibration Results:")
    print(f"  Bias:  [{bias[0]:.4f}, {bias[1]:.4f}, {bias[2]:.4f}] m/s²")
    print(f"  Scale: {scale:.4f}")
    
    # Validate calibration
    print(f"\nValidation (applying calibration):")
    for m in measurements:
        calibrated = (m['measured'] - bias) * scale
        expected_val = m['expected'] * 9.81
        error = calibrated - expected_val
        print(f"  {m['orientation'][:20]:20} Error: [{error[0]:6.3f}, {error[1]:6.3f}, {error[2]:6.3f}]")
    
    return {
        'bias': bias,
        'scale': scale,
        'measurements': measurements
    }


def test_bias_and_noise(imu_reader, duration=60):
    """
    Measure bias and noise with IMU stationary
    Place IMU on flat, stable surface
    """
    print("="*70)
    print("  Bias and Noise Test")
    print("="*70)
    print(f"\nPlace IMU on a flat, stable surface.")
    print(f"Collecting data for {duration} seconds...")
    input("Press Enter to start...")
    
    samples = []
    start_time = time.time()
    
    while time.time() - start_time < duration:
        accel, gyro, timestamp = imu_reader.get_latest()
        if accel is not None:
            samples.append({
                'accel': accel,
                'gyro': gyro,
                'timestamp': timestamp
            })
        time.sleep(0.01)
    
    if len(samples) < 100:
        print("ERROR: Not enough samples!")
        return
    
    # Analyze accelerometer
    accel_data = np.array([s['accel'] for s in samples])
    accel_mean = np.mean(accel_data, axis=0)
    accel_std = np.std(accel_data, axis=0)
    
    # Expected: Z should be ~9.81, X and Y should be ~0
    accel_bias = accel_mean - np.array([0, 0, 9.81])
    
    print("\n" + "="*70)
    print("Accelerometer:")
    print(f"  Mean:  [{accel_mean[0]:.4f}, {accel_mean[1]:.4f}, {accel_mean[2]:.4f}] m/s²")
    print(f"  Std:   [{accel_std[0]:.4f}, {accel_std[1]:.4f}, {accel_std[2]:.4f}] m/s²")
    print(f"  Bias:  [{accel_bias[0]:.4f}, {accel_bias[1]:.4f}, {accel_bias[2]:.4f}] m/s²")
    
    # Analyze gyroscope (estimated)
    gyro_data = np.array([s['gyro'] for s in samples])
    gyro_mean = np.mean(gyro_data, axis=0)
    gyro_std = np.std(gyro_data, axis=0)
    
    print("\nGyroscope (estimated from accel):")
    print(f"  Mean:  [{gyro_mean[0]:.4f}, {gyro_mean[1]:.4f}, {gyro_mean[2]:.4f}] rad/s")
    print(f"  Std:   [{gyro_std[0]:.4f}, {gyro_std[1]:.4f}, {gyro_std[2]:.4f}] rad/s")
    
    # Calculate Allan variance for noise characterization
    print("\nNoise Characteristics:")
    print(f"  Accel noise density: {np.mean(accel_std):.6f} m/s²")
    print(f"  Gyro noise density:  {np.mean(gyro_std):.6f} rad/s")
    
    print("\nRecommended config values:")
    print(f"  IMU.NoiseAcc: {np.mean(accel_std):.6f}")
    print(f"  IMU.NoiseGyro: {np.mean(gyro_std):.6f}")
    print("="*70)


def main():
    parser = argparse.ArgumentParser(description='Calibrate ADXL345 IMU')
    parser.add_argument('--mode', choices=['calibrate', 'test'], default='test',
                       help='Calibration mode or noise test')
    parser.add_argument('--bus', type=int, default=1, help='I2C bus number')
    parser.add_argument('--address', type=lambda x: int(x, 0), default=ADXL345.ADDR_DEFAULT,
                       help='I2C address')
    parser.add_argument('--duration', type=int, default=10,
                       help='Duration per measurement (seconds)')
    
    args = parser.parse_args()
    
    # Initialize IMU
    print("Initializing IMU...")
    imu_reader = IMUReader(bus_number=args.bus, address=args.address, rate=100)
    
    if not imu_reader.open():
        print("ERROR: Failed to open IMU")
        return 1
    
    imu_reader.start()
    time.sleep(1)  # Let it stabilize
    
    try:
        if args.mode == 'calibrate':
            result = calibrate_accelerometer(imu_reader, args.duration)
            if result:
                print("\n✓ Calibration complete!")
                print("\nYou can apply these values in your code or config file.")
        else:  # test
            test_bias_and_noise(imu_reader, args.duration)
    
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    
    finally:
        imu_reader.close()
    
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())
