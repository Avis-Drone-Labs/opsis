
import smbus
import time
import math
import struct

bus = smbus.SMBus(1)
MPU = 0x68

# Wake up MPU6050
bus.write_byte_data(MPU, 0x6B, 0x01)

# Digital low-pass filter
bus.write_byte_data(MPU, 0x1A, 0x03)

# Sampling rate: 200 Hz
bus.write_byte_data(MPU, 0x19, 0x04)

# Gyroscope range: +/- 500 degrees/s
bus.write_byte_data(MPU, 0x1B, 0x08)

# Accelerometer range: +/- 4g
bus.write_byte_data(MPU, 0x1C, 0x08)

time.sleep(0.1)

print("MPU6050 connected")

try:

    while True:

        data = bus.read_i2c_block_data(MPU, 0x3B, 14)

        ax, ay, az, temp, gx, gy, gz = struct.unpack(
            ">7h", bytes(data)
        )

        # Accelerometer in m/s^2
        ax = ax / 8192.0 * 9.80665
        ay = ay / 8192.0 * 9.80665
        az = az / 8192.0 * 9.80665

        # Gyroscope in rad/s
        gx = math.radians(gx / 65.5)
        gy = math.radians(gy / 65.5)
        gz = math.radians(gz / 65.5)

        acceleration = math.sqrt(
            ax**2 + ay**2 + az**2
        )

        print(
            f"ACC: {ax:7.3f}, {ay:7.3f}, {az:7.3f} | "
            f"GYRO: {gx:7.3f}, {gy:7.3f}, {gz:7.3f} | "
            f"|ACC|: {acceleration:.3f}"
        )

        time.sleep(0.1)

except KeyboardInterrupt:

    print("\nIMU test stopped")

finally:

    bus.close()
