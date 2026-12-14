"""Offline regression tests run inside the arm64 image, without physical devices."""
import math
import tempfile
import sys
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
import onnxruntime as ort

from hd1910 import HD1910, STEP, packet
from lsm6dsv16x import LSM6DSV16X
from esp32_link import esp32_backend
from constants import MOTOR_TO_ID, MOTOR_SIGN
import zero3w_check
from neutral_offset import load_neutral_offsets, save_neutral_offsets


class Wire:
    """HLS_2 bus with echo and reversed reply order, to exercise frame parsing."""
    def __init__(self):
        self.buf = bytearray()
        self.commands = []

    @property
    def in_waiting(self):
        return len(self.buf)

    def read(self, n):
        data = self.buf[:n]
        del self.buf[:n]
        return bytes(data)

    def reset_input_buffer(self):
        self.buf.clear()

    def write(self, message):
        assert sum(message[2:]) & 255 == 255
        self.commands.append(message)
        if message[4] == 1:
            self.buf.extend(message + packet(message[2], 0, []))
        if message[4] == 0x82:
            addr, width = message[5:7]
            self.buf.extend(message)
            for i in reversed(message[7:-1]):
                feedback = bytearray(15)
                feedback[:2] = (2048+i).to_bytes(2, 'little')
                feedback[2:4] = (0x8003).to_bytes(2, 'little')
                feedback[13:15] = (0x8002).to_bytes(2, 'little')
                values = {9: bytes(2), 11: bytes([255,15]), 40: bytes(1), 56: feedback, 33: bytes(1), 62: bytes([74]), 21: bytes([32])}
                self.buf.extend(packet(i, 0, values[addr][:width]))
        return len(message)


class Adaptation(unittest.TestCase):
    def test_bus(self):
        bus = Wire()
        ids = list(range(1, 21))
        with patch("hd1910.serial.Serial", return_value=bus):
            ctrl = HD1910("/dev/null", 1000000, 0.05)
        self.assertEqual(ctrl.sync_read_present_position(ids), [i*STEP for i in ids])
        self.assertEqual(ctrl.sync_read_present_velocity(ids), [-3]*20)
        self.assertEqual(ctrl.sync_read_present_current(ids), [-2]*20)
        self.assertEqual(ctrl.read_present_input_voltage(1), 74)
        self.assertEqual(ctrl.ping(7), 0)
        with patch("hd1910.MOTION_ENABLED") as flag, patch("hd1910.PROFILE_CONFIRMED") as profile:
            profile.is_file.return_value = False
            flag.is_file.return_value = True
            ctrl.sync_write_torque_enable([1], [False])
            self.assertEqual(bus.commands[-1], packet(254, 0x83, [40,1,1,0]))
            with self.assertRaises(RuntimeError):
                ctrl.sync_write_torque_enable([21], [False])
            with self.assertRaises(RuntimeError):
                ctrl.sync_write_goal_position([1], [0])
            profile.is_file.return_value = True
            flag.is_file.return_value = False
            with self.assertRaises(RuntimeError):
                ctrl.sync_write_goal_position([1], [0])
            ctrl.sync_write_torque_enable([1], [False])
            flag.is_file.return_value = True
            with patch("neutral_offset.load_neutral_offsets", return_value=dict.fromkeys(MOTOR_TO_ID, 0)):
                ctrl.sync_write_position_p_gain([1], [125])
            self.assertEqual(bus.commands[-1], packet(254, 0x83, [50,1,1,10]))
            with patch("neutral_offset.load_neutral_offsets", return_value={}):
                with self.assertRaises(RuntimeError):
                    ctrl.sync_write_torque_enable([1], [True])
            with patch("neutral_offset.load_neutral_offsets", return_value=dict.fromkeys(MOTOR_TO_ID, 0)):
                ctrl.sync_write_torque_enable([1], [True])
            self.assertEqual(bus.commands[-2], packet(254, 0x83, [42,2,1,1,8]))
            self.assertEqual(bus.commands[-1], packet(254, 0x83, [40,1,1,1]))
        self.assertEqual(sorted(MOTOR_TO_ID.values()), ids)
        self.assertEqual(esp32_backend(), "usb")

    @patch("zero3w_check.PROFILE_CONFIRMED")
    def test_branch_calibration(self, profile):
        profile.is_file.return_value = True
        self.assertEqual(sorted(i for group in zero3w_check.BRANCHES.values() for i in group), list(range(1, 21)))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "neutral.json"
            wire = Wire()
            for args in (["--branch", "J3"], ["--id", "19"]):
                with patch.object(sys, "argv", ["check", "--save-neutral", *args]), \
                     patch("zero3w_check.MOTION_ENABLED") as flag, \
                     patch("hd1910.serial.Serial", return_value=wire), \
                     patch("zero3w_check.load_neutral_offsets", lambda: load_neutral_offsets(path)), \
                     patch("zero3w_check.save_neutral_offsets", lambda offsets: save_neutral_offsets(offsets, path)):
                    flag.exists.return_value = False
                    zero3w_check.main()
            self.assertTrue(all(cmd[4] == 0x82 for cmd in wire.commands))
            offsets = load_neutral_offsets(path)
            self.assertEqual(len(offsets), 7)
            self.assertEqual(offsets["left_hip_yaw"], 7 * STEP * MOTOR_SIGN["left_hip_yaw"])
            with patch.dict(MOTOR_SIGN, head=-MOTOR_SIGN["head"]):
                with self.assertRaises(ValueError):
                    load_neutral_offsets(path)

    def test_fault_and_limits(self):
        with patch("hd1910.serial.Serial", return_value=Wire()):
            ctrl = HD1910("/dev/null", 1000000, 0.05)
        with patch.object(ctrl, "_read", return_value=[8 << 72]):
            with self.assertRaises(OSError):
                ctrl.sync_read_present_position([1])
        with patch.object(ctrl, "sync_read_raw_max_position_limit", return_value=[0]):
            with self.assertRaises(ValueError):
                ctrl.check_position_mode([1])

    def test_usb_selection(self):
        with patch("esp32_link.esp32_ports", return_value=["/dev/ttyS2"]), patch("esp32_link.MOTOR_UART", "/dev/ttyS2"):
            with self.assertRaises(ValueError):
                zero3w_check.find_esp32_port()
        with patch("esp32_link.esp32_ports", return_value=["a", "b"]):
            with self.assertRaises(RuntimeError):
                zero3w_check.find_esp32_port()

    def test_imu(self):
        import struct
        with patch("lsm6dsv16x.SMBus") as factory:
            bus = factory.return_value
            bus.read_byte_data.return_value = 0x70
            bus.read_i2c_block_data.return_value = struct.pack("<6h", 1000,0,0,0,0,16384)
            imu = LSM6DSV16X(3)
            gyro, acc = imu.read_sample()
            self.assertAlmostEqual(gyro[0], math.radians(8.75))
            self.assertAlmostEqual(acc[2], 0.999424)
            q, _, _ = imu.sample(0.005)
            self.assertAlmostEqual(np.linalg.norm(q), 1)

    def test_models(self):
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        models = sorted(Path("src/agents").glob("*.onnx"))
        self.assertGreaterEqual(len(models), 8)
        for model in models:
            with self.subTest(model=model.name):
                session = ort.InferenceSession(str(model), opts, providers=["CPUExecutionProvider"])
                inputs = {t.name: np.zeros([v if isinstance(v,int) else 1 for v in t.shape],
                                            dtype=np.float32) for t in session.get_inputs()}
                outputs = session.run(None, inputs)
                self.assertTrue(all(np.isfinite(v).all() for v in outputs))


if __name__ == "__main__":
    unittest.main()
