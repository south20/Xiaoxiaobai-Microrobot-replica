"""Read-only bring-up; --save-neutral records the supported robot's model-zero pose."""
import argparse
import math
import time

import numpy as np
from ahrs.common.dcm import DCM

from constants import IMU_I2C_BUS, MOTOR_SERIAL_PORT, MOTOR_SIGN, MOTOR_TO_ID
from esp32_link import find_esp32_port
from hardware_profile import RADXA
from hd1910 import HD1910, MOTION_ENABLED, PROFILE_CONFIRMED
from lsm6dsv16x import LSM6DSV16X
from neutral_offset import load_neutral_offsets, save_neutral_offsets


def measure_up(imu, pose):
    input(f"支撑整机，让躯干 {pose} 朝正上方，保持静止后按回车：")
    samples = []
    for _ in range(100):
        gyro, acc = imu.read_sample()
        if np.linalg.norm(gyro) > 0.1 or not 0.9 < np.linalg.norm(acc) < 1.1:
            raise ValueError("IMU moved; repeat the measurement")
        samples.append(acc)
        time.sleep(.01)
    v = np.mean(samples, axis=0)
    return v / np.linalg.norm(v)


def measure_mount(imu):
    z = measure_up(imu, "+Z（头部方向）")
    x = measure_up(imu, "+X（机身前方）")
    if abs(x @ z) > 0.12:
        raise ValueError("poses must be 90 degrees apart")
    x -= z * (z @ x)
    x /= np.linalg.norm(x)
    q = DCM(np.stack([x, np.cross(z, x), z])).to_quaternion()
    print("/etc/xiaoxiaobai-imu-mount (w x y z):", *q)


BRANCHES = {"J1": (19, 20), "J3": (7, 2, 3, 4, 5, 6), "J4": (1, 8, 9, 10, 11, 12),
            "J5": (16, 17, 18), "J6": (13, 14, 15)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--save-neutral", action="store_true")
    options.add_argument("--measure-mount", action="store_true")
    options.add_argument("--ping", action="store_true", help="unicast ping, requires --id")
    parser.add_argument("--baud", type=int, default=1000000, help="baud rate for --ping")
    parser.add_argument("--branch", choices=BRANCHES)
    parser.add_argument("--id", type=int, choices=range(1, 21), help="read a single joint")
    args = parser.parse_args()
    if not RADXA:
        parser.error("requires the ZERO 3W profile")
    if args.id and args.branch or args.measure_mount and (args.id or args.branch):
        parser.error("choose only one of --id, --branch, --measure-mount")
    if args.save_neutral and MOTION_ENABLED.exists():
        parser.error("disable motion before calibration")
    if args.measure_mount:
        measure_mount(LSM6DSV16X(IMU_I2C_BUS))
        return
    if args.ping:
        if not args.id or not 38400 <= args.baud <= 1000000:
            parser.error("ping requires --id and baud in 38400..1000000")
        status = HD1910(MOTOR_SERIAL_PORT, args.baud, 0.1).ping(args.id)
        print(f"ID {args.id}, {args.baud} baud, ping status 0x{status:02x}")
        if status:
            raise SystemExit(1)
        return
    if args.baud != 1000000:
        parser.error("--baud only applies to ping")
    if args.save_neutral and not PROFILE_CONFIRMED.is_file():
        parser.error("confirm HLS_2 table before calibration")
    servo = HD1910(MOTOR_SERIAL_PORT, 1000000, 0.1)
    joints = {n: i for n, i in MOTOR_TO_ID.items() if (args.id is None or i == args.id)
              and (not args.branch or i in BRANCHES[args.branch])}
    ids = list(joints.values())
    pos = servo.sync_read_present_position(ids)
    volts = servo.sync_read_present_input_voltage(ids)
    modes = servo.sync_read_operating_mode(ids)
    for (name, i), angle, voltage, mode in zip(joints.items(), pos, volts, modes):
        print(f"{i:2} {name:22} {math.degrees(angle):7.2f} deg   {voltage/10:.1f} V   mode {mode}")
    if args.save_neutral:
        servo.check_position_mode(ids)
        if any(servo.sync_read_torque_enable(ids)):
            raise ValueError("release torque before capturing neutral")
        offsets = load_neutral_offsets()
        for name, angle in zip(joints, pos):
            if not -math.pi <= angle < math.pi:
                raise ValueError(f"{name} outside single turn")
            offsets[name] = angle * MOTOR_SIGN[name]
        print(save_neutral_offsets(offsets), f"{len(offsets)}/20")
        return
    if args.id or args.branch:
        return
    imu = LSM6DSV16X(IMU_I2C_BUS)
    time.sleep(.04)
    gyro, accel = imu.read_sample()
    print("IMU rad/s", gyro, "acceleration g", accel)
    print("XIAO USB", find_esp32_port() or "NOT FOUND")


if __name__ == "__main__":
    main()
