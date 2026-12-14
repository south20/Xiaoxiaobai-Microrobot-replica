"""LSM6DSV16X on the custom IMU expansion board; scale and ODR per ST's lsm6dsv16x_reg."""
import math
import struct

import numpy as np
from ahrs.filters import Madgwick
from ahrs.common.quaternion import Quaternion
from smbus3 import SMBus


class LSM6DSV16X:
    def __init__(self, bus):
        self.bus = SMBus(bus)
        try:
            for addr in (0x6a, 0x6b):
                try:
                    if self.bus.read_byte_data(addr, 0x0f) == 0x70:
                        break
                except OSError:
                    continue
            else:
                raise OSError(f"LSM6DSV16X not found on I2C-{bus}")
            self.addr = addr
            # BDU + auto increment, 250 dps, 2 g, accel/gyro high performance 240 Hz
            for register, value in ((0x12, 0x44), (0x15, 1), (0x17, 0), (0x10, 7), (0x11, 7)):
                self.bus.write_byte_data(addr, register, value)
        except Exception:
            self.bus.close()
            raise
        from constants import IMU_SENSOR_TO_BODY, IMU_MOUNT_QUAT
        # Present the same virtual IMU orientation as the trained MuJoCo site.
        self.to_policy = Quaternion(IMU_MOUNT_QUAT).to_DCM().T @ Quaternion(IMU_SENSOR_TO_BODY).to_DCM()
        self.filter = Madgwick()
        self.q = [1., 0., 0., 0.]

    def read_sample(self):
        buf = self.bus.read_i2c_block_data(self.addr, 0x22, 12)
        raw = struct.unpack("<6h", bytes(buf))
        gyro = np.asarray(raw[:3]) * math.radians(0.00875)
        acc = np.asarray(raw[3:]) * 0.000061
        return gyro, acc

    def read_accelerometer(self):
        return self.to_policy @ self.read_sample()[1]

    def sample(self, dt):
        gyro, acc = self.read_sample()
        gyro, acc = self.to_policy @ gyro, self.to_policy @ acc
        self.q = self.filter.updateIMU(np.asarray(self.q), gyr=gyro, acc=acc, dt=dt)
        return self.q, gyro, acc
