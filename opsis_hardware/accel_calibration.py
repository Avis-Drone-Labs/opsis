
import smbus
import time
import math
import struct
import numpy as np
import json

bus = smbus.SMBus(1)
MPU = 0x68

# MPU6050 configuration
bus.write_byte_data(MPU, 0x6B, 0x01)
bus.write_byte_data(MPU, 0x1A, 0x03)
bus.write_byte_data(MPU, 0x19, 0x04)
bus.write_byte_data(MPU, 0x1B, 0x08)
bus.write_byte_data(MPU, 0x1C, 0x08)

G = 9.80665
SAMPLES = 500

# Calibration tolerances
MIN_AXIS = 7.5
MAX_OTHER = 2.5
MAX_GYRO = 0.08
HOLD_TIME = 2.0

GYRO_BIAS = np.array([
    -0.03566081,
    -0.03192420,
     0.00018146
])

results = {}


def read_imu():

    data = bus.read_i2c_block_data(MPU, 0x3B, 14)

    ax, ay, az, temp, gx, gy, gz = struct.unpack(
        ">7h", bytes(data)
    )

    accel = np.array([ax, ay, az]) / 8192.0 * G

    gyro = np.array([gx, gy, gz]) / 65.5
    gyro = np.radians(gyro) - GYRO_BIAS

    return accel, gyro


def correct_position(accel, gyro, axis, sign):

    main_axis = accel[axis] * sign

    other_axes = np.delete(accel, axis)

    aligned = (
        main_axis >= MIN_AXIS
        and np.all(np.abs(other_axes) < MAX_OTHER)
    )

    stationary = np.linalg.norm(gyro) < MAX_GYRO

    return aligned and stationary


positions = [
    ("+X", 0, 1),
    ("-X", 0, -1),
    ("+Y", 1, 1),
    ("-Y", 1, -1),
    ("+Z", 2, 1),
    ("-Z", 2, -1)
]


try:

    for position, axis, sign in positions:

        print("\n" + "=" * 60)
        print(f"TARGET POSITION: {position}")
        print("Rotate the assembly until correctly aligned")
        print("=" * 60)

        stable_start = None
        measurements = []

        while len(measurements) < SAMPLES:

            accel, gyro = read_imu()

            valid = correct_position(
                accel, gyro, axis, sign
            )

            if valid:

                if stable_start is None:
                    stable_start = time.monotonic()

                stable_time = time.monotonic() - stable_start

                if stable_time >= HOLD_TIME:

                    measurements.append(accel)

                    status = (
                        f"COLLECTING "
                        f"{len(measurements)}/{SAMPLES}"
                    )

                else:

                    status = (
                        f"HOLD STILL "
                        f"{stable_time:.1f}/{HOLD_TIME:.1f}s"
                    )

            else:

                stable_start = None
                measurements = []

                status = "ADJUST POSITION / HOLD STILL"

            print(
                f"\rX: {accel[0]:+7.2f} | "
                f"Y: {accel[1]:+7.2f} | "
                f"Z: {accel[2]:+7.2f} | "
                f"{status:35s}",
                end="",
                flush=True
            )

            time.sleep(0.005)

        average = np.mean(measurements, axis=0)

        results[position] = average

        print("\n")
        print(f"{position} COMPLETE")
        print(f"Average X: {average[0]:.4f}")
        print(f"Average Y: {average[1]:.4f}")
        print(f"Average Z: {average[2]:.4f}")

        time.sleep(1)


    bias = np.zeros(3)
    scale = np.zeros(3)

    for i, axis in enumerate(["X", "Y", "Z"]):

        positive = results["+" + axis][i]
        negative = results["-" + axis][i]

        bias[i] = (positive + negative) / 2

        scale[i] = (2 * G) / (positive - negative)


    print("\n" + "=" * 60)
    print("CALIBRATION COMPLETE")
    print("=" * 60)

    print("\nAccelerometer bias (m/s^2):")

    for i, axis in enumerate(["X", "Y", "Z"]):
        print(f"{axis}: {bias[i]:.8f}")

    print("\nAccelerometer scale factors:")

    for i, axis in enumerate(["X", "Y", "Z"]):
        print(f"{axis}: {scale[i]:.8f}")

    calibration = {
        "accel_bias": bias.tolist(),
        "accel_scale": scale.tolist(),
        "gyro_bias": GYRO_BIAS.tolist()
    }

    with open("imu_calibration.json", "w") as file:

        json.dump(calibration, file, indent=4)

    print("\nSaved to imu_calibration.json")

except KeyboardInterrupt:

    print("\nCalibration stopped")

finally:

    bus.close()
