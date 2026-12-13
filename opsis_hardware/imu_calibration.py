
import smbus
import time
import math
import struct
import numpy as np

bus = smbus.SMBus(1)
MPU = 0x68

# Configure MPU6050
bus.write_byte_data(MPU, 0x6B, 0x01)
bus.write_byte_data(MPU, 0x1A, 0x03)
bus.write_byte_data(MPU, 0x19, 0x04)
bus.write_byte_data(MPU, 0x1B, 0x08)
bus.write_byte_data(MPU, 0x1C, 0x08)

samples = 2000
gyro_data = []

print("Keep the IMU completely stationary")
time.sleep(3)

print("Calibrating gyroscope...")

for i in range(samples):

    data = bus.read_i2c_block_data(MPU, 0x3B, 14)

    ax, ay, az, temp, gx, gy, gz = struct.unpack(
        ">7h", bytes(data)
    )

    gx = math.radians(gx / 65.5)
    gy = math.radians(gy / 65.5)
    gz = math.radians(gz / 65.5)

    gyro_data.append([gx, gy, gz])

    if (i + 1) % 200 == 0:
        print(f"Progress: {(i + 1) / samples * 100:.0f}%")

    time.sleep(0.005)

bias = np.mean(gyro_data, axis=0)
noise = np.std(gyro_data, axis=0)

print("\nCalibration complete")

print("\nGyroscope bias (rad/s):")
print(f"X: {bias[0]:.8f}")
print(f"Y: {bias[1]:.8f}")
print(f"Z: {bias[2]:.8f}")

print("\nGyroscope standard deviation (rad/s):")
print(f"X: {noise[0]:.8f}")
print(f"Y: {noise[1]:.8f}")
print(f"Z: {noise[2]:.8f}")

bus.close()
