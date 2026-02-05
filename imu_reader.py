#!/usr/bin/env python3
"""
IMU Reader for ADXL345 Accelerometer on I2C
Reads acceleration data from ADXL345 sensor on Jetson Nano
"""

import time
import numpy as np
from threading import Thread, Lock
import struct

try:
    import smbus2 as smbus
    SMBUS_AVAILABLE = True
except ImportError:
    SMBUS_AVAILABLE = False
    print("WARNING: smbus2 not available. Install with: pip3 install smbus2")


class ADXL345:
    """ADXL345 3-axis accelerometer driver"""
    
    # ADXL345 Registers
    POWER_CTL = 0x2D
    DATA_FORMAT = 0x31
    BW_RATE = 0x2C
    DATAX0 = 0x32
    
    # ADXL345 I2C addresses
    ADDR_DEFAULT = 0x53
    ADDR_ALT = 0x1D
    
    def __init__(self, bus_number=0, address=ADDR_DEFAULT):
        """Initialize ADXL345"""
        self.bus_number = bus_number
        self.address = address
        self.bus = None
        self.scale = 0.0039  # Scale for ±2g range (4mg/LSB)
        
        if not SMBUS_AVAILABLE:
            raise RuntimeError("smbus2 not available")
        
    def open(self):
        """Open I2C connection and initialize sensor"""
        try:
            self.bus = smbus.SMBus(self.bus_number)
            
            # Test connection
            device_id = self.bus.read_byte_data(self.address, 0x00)
            if device_id != 0xE5:
                raise RuntimeError(f"ADXL345 not found at 0x{self.address:02X} (got ID: 0x{device_id:02X})")
            
            # Set to measurement mode
            self.bus.write_byte_data(self.address, self.POWER_CTL, 0x08)
            
            # Set data format: ±16g range, full resolution
            self.bus.write_byte_data(self.address, self.DATA_FORMAT, 0x0B)
            self.scale = 0.0039 * 4  # 16g range
            
            # Set output data rate to 100 Hz
            self.bus.write_byte_data(self.address, self.BW_RATE, 0x0A)
            
            print(f"✓ ADXL345 initialized at I2C bus {self.bus_number}, address 0x{self.address:02X}")
            print(f"  Range: ±16g, Rate: 100Hz")
            
            return True
            
        except Exception as e:
            print(f"✗ Error initializing ADXL345: {e}")
            return False
    
    def read_acceleration(self):
        """Read acceleration from sensor (in m/s²)"""
        try:
            # Read 6 bytes starting from DATAX0
            data = self.bus.read_i2c_block_data(self.address, self.DATAX0, 6)
            
            # Convert to signed 16-bit integers
            x = struct.unpack('<h', bytes(data[0:2]))[0]
            y = struct.unpack('<h', bytes(data[2:4]))[0]
            z = struct.unpack('<h', bytes(data[4:6]))[0]
            
            # Convert to g, then to m/s² (1g = 9.81 m/s²)
            ax = x * self.scale * 9.81
            ay = y * self.scale * 9.81
            az = z * self.scale * 9.81
            
            return np.array([ax, ay, az], dtype=np.float64)
            
        except Exception as e:
            print(f"Error reading ADXL345: {e}")
            return None
    
    def close(self):
        """Close I2C connection"""
        if self.bus:
            self.bus.close()


class IMUReader:
    """IMU Reader with threading support"""
    
    def __init__(self, bus_number=1, address=ADXL345.ADDR_DEFAULT, rate=100):
        """
        Initialize IMU reader
        
        Args:
            bus_number: I2C bus number (0 for Jetson Nano)
            address: I2C address of ADXL345
            rate: Reading rate in Hz
        """
        self.bus_number = bus_number
        self.address = address
        self.rate = rate
        self.dt = 1.0 / rate
        
        self.accel_sensor = None
        self.running = False
        self.thread = None
        
        # Data storage
        self.lock = Lock()
        self.latest_accel = np.zeros(3)
        self.latest_gyro = np.zeros(3)  # Estimated from accel
        self.latest_timestamp = 0.0
        
        # For gyro estimation
        self.prev_accel = np.zeros(3)
        self.prev_timestamp = 0.0
        
        # Statistics
        self.sample_count = 0
        self.error_count = 0
        
    def open(self):
        """Open IMU sensor"""
        try:
            self.accel_sensor = ADXL345(self.bus_number, self.address)
            if not self.accel_sensor.open():
                return False
            
            # Warm up - read a few samples
            for _ in range(5):
                self.accel_sensor.read_acceleration()
                time.sleep(0.01)
            
            return True
            
        except Exception as e:
            print(f"Error opening IMU: {e}")
            return False
    
    def estimate_angular_velocity(self, accel, timestamp):
        """
        Estimate angular velocity from acceleration changes
        This is a simplified approximation - not as accurate as real gyroscope
        """
        if self.prev_timestamp == 0:
            self.prev_timestamp = timestamp
            self.prev_accel = accel.copy()
            return np.zeros(3)
        
        dt = timestamp - self.prev_timestamp
        if dt <= 0:
            return np.zeros(3)
        
        # Simple finite difference approximation
        # This is very rough and only for basic motion estimation
        accel_change = accel - self.prev_accel
        
        # Cross product to estimate rotation
        gyro = np.cross(self.prev_accel, accel) / (dt * 9.81 * 9.81)
        
        # Limit to reasonable range
        gyro = np.clip(gyro, -10, 10)  # rad/s
        
        self.prev_accel = accel.copy()
        self.prev_timestamp = timestamp
        
        return gyro
    
    def read_loop(self):
        """Background reading loop"""
        print(f"IMU reading thread started at {self.rate} Hz")
        
        while self.running:
            try:
                # Read acceleration
                accel = self.accel_sensor.read_acceleration()
                timestamp = time.time()
                
                if accel is not None:
                    # Estimate gyro from accel changes
                    gyro = self.estimate_angular_velocity(accel, timestamp)
                    
                    # Update latest data
                    with self.lock:
                        self.latest_accel = accel
                        self.latest_gyro = gyro
                        self.latest_timestamp = timestamp
                        self.sample_count += 1
                else:
                    self.error_count += 1
                
                # Sleep to maintain rate
                time.sleep(self.dt)
                
            except Exception as e:
                print(f"Error in IMU read loop: {e}")
                self.error_count += 1
                time.sleep(0.1)
    
    def start(self):
        """Start reading thread"""
        if self.running:
            return
        
        self.running = True
        self.thread = Thread(target=self.read_loop, daemon=True)
        self.thread.start()
        print("✓ IMU reader started")
    
    def stop(self):
        """Stop reading thread"""
        if not self.running:
            return
        
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        print("IMU reader stopped")
    
    def get_latest(self):
        """
        Get latest IMU reading
        
        Returns:
            tuple: (accel, gyro, timestamp) or (None, None, None) if no data
        """
        with self.lock:
            if self.sample_count == 0:
                return None, None, None
            return self.latest_accel.copy(), self.latest_gyro.copy(), self.latest_timestamp
    
    def get_stats(self):
        """Get reader statistics"""
        return {
            'samples': self.sample_count,
            'errors': self.error_count,
            'rate': self.sample_count / max(time.time() - self.prev_timestamp, 1)
        }
    
    def close(self):
        """Close IMU reader"""
        self.stop()
        if self.accel_sensor:
            self.accel_sensor.close()
        print("IMU closed")


def test_imu(bus=0, address=ADXL345.ADDR_DEFAULT, duration=10):
    """Test IMU reading"""
    print("="*60)
    print("IMU Test - ADXL345 Accelerometer")
    print("="*60)
    print(f"I2C Bus: {bus}")
    print(f"Address: 0x{address:02X}")
    print(f"Duration: {duration}s")
    print()
    
    reader = IMUReader(bus_number=bus, address=address, rate=100)
    
    if not reader.open():
        print("Failed to open IMU")
        return False
    
    reader.start()
    
    print("Reading IMU data... Press Ctrl+C to stop\n")
    print("Time\t\tAccel (m/s²)\t\t\t\tGyro (rad/s) [estimated]")
    print("-"*80)
    
    start_time = time.time()
    
    try:
        while time.time() - start_time < duration:
            accel, gyro, timestamp = reader.get_latest()
            
            if accel is not None:
                print(f"{timestamp:.3f}\t"
                      f"[{accel[0]:7.3f}, {accel[1]:7.3f}, {accel[2]:7.3f}]\t"
                      f"[{gyro[0]:6.3f}, {gyro[1]:6.3f}, {gyro[2]:6.3f}]")
            
            time.sleep(0.1)
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    
    finally:
        reader.close()
        stats = reader.get_stats()
        print("\n" + "="*60)
        print("Statistics:")
        print(f"  Samples: {stats['samples']}")
        print(f"  Errors: {stats['errors']}")
        print(f"  Rate: {stats['rate']:.1f} Hz")
        print("="*60)
    
    return True


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Test ADXL345 IMU')
    parser.add_argument('--bus', type=int, default=0, help='I2C bus number')
    parser.add_argument('--address', type=lambda x: int(x, 0), default=ADXL345.ADDR_DEFAULT,
                       help='I2C address (0x53 or 0x1D)')
    parser.add_argument('--duration', type=int, default=10, help='Test duration in seconds')
    
    args = parser.parse_args()
    
    test_imu(args.bus, args.address, args.duration)
