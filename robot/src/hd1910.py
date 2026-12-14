"""Feetech HLS_2 grouped reads and RAM writes. Positions in centered radians."""
import math
from pathlib import Path
import time

import serial

STEP = math.tau / 4096
PROFILE_CONFIRMED = Path("/etc/xiaoxiaobai-hls2-confirmed")
MOTION_ENABLED = Path("/etc/xiaoxiaobai-motion-enabled")


def signed_word(value):
    return -(value & 0x7fff) if value & 0x8000 else value


def packet(device, instruction, params):
    body = bytes([device, len(params) + 2, instruction]) + bytes(params)
    return b"\xff\xff" + body + bytes([~sum(body) & 255])


class HD1910:
    def __init__(self, serial_port, baudrate, timeout):
        self.port = serial.Serial(serial_port, baudrate=baudrate, timeout=timeout,
                                  write_timeout=timeout, exclusive=True)
        self.timeout = timeout
        self.factory_p = {}
        self.feedback = {}
        self.feedback_time = 0.

    def ping(self, device):
        """Unicast only. Discard local echo and require a valid status checksum."""
        if not 1 <= device <= 20:
            raise ValueError("expected joint ID 1..20")
        request = packet(device, 1, [])
        self.port.reset_input_buffer()
        self.port.write(request)
        deadline = time.monotonic() + self.timeout
        data = bytearray()
        while time.monotonic() < deadline:
            data.extend(self.port.read(max(1, self.port.in_waiting)))
            while len(data) >= 6:
                frame = data[:6]
                if frame[:4] == request[:4] and sum(frame[2:]) & 255 == 255:
                    if frame != request:
                        return frame[4]
                    del data[:6]
                else:
                    del data[0]
        raise TimeoutError(f"No unambiguous ping reply from ID {device}")

    def _read(self, ids, address, width):
        ids = list(ids)
        if len(set(ids)) != len(ids) or any(i < 1 or i > 253 for i in ids):
            raise ValueError("invalid or duplicate servo IDs")
        result = {}
        for offset in range(0, len(ids), 4):
            group = ids[offset:offset + 4]
            request = packet(254, 0x82, [address, width, *group])
            self.port.reset_input_buffer()
            self.port.write(request)
            deadline = time.monotonic() + self.timeout
            buf = bytearray()
            pending = set(group)
            while pending:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"HD1910 register {address}: missing IDs {sorted(pending)}")
                buf.extend(self.port.read(max(1, self.port.in_waiting)))
                while len(buf) >= 4:
                    if buf[:2] != b"\xff\xff" or buf[2] not in pending or buf[3] != width + 2:
                        del buf[0]
                        continue
                    size = width + 6
                    if len(buf) < size:
                        break
                    reply = buf[:size]
                    if sum(reply[2:]) & 255 != 255:
                        del buf[0]
                        continue
                    del buf[:size]
                    if reply[4]:
                        raise OSError(f"HD1910 ID {reply[2]} status 0x{reply[4]:02x}")
                    pending.remove(reply[2])
                    result[reply[2]] = int.from_bytes(reply[5:-1], "little")
        return [result[i] for i in ids]

    def _write(self, ids, address, width, values):
        if len(ids) != len(values) or len(set(ids)) != len(ids) or any(not 1 <= i <= 253 for i in ids):
            raise ValueError("invalid servo write")
        # Zero torque only: no position, gain, damping or broadcast-ID writes.
        release = (address == 40 and width == 1 and all(1 <= i <= 20 for i in ids)
                   and all(type(v) in (bool, int) and v == 0 for v in values))
        if not release and not PROFILE_CONFIRMED.is_file():
            raise RuntimeError("Verify HLS_2 control table before any register write")
        if not release and not MOTION_ENABLED.is_file():
            raise RuntimeError("Motion disabled: commission joints and IMU before enabling torque.")
        params = [address, width]
        for motor, value in zip(ids, values):
            params.extend([motor, *int(value).to_bytes(width, "little")])
        if ids:
            self.port.write(packet(254, 0x83, params))

    def release_all_verified(self):
        ids = list(range(1, 21))
        for _ in range(3):
            try:
                self.sync_write_torque_enable(ids, [False] * 20)
                self.port.flush()
                if self._read(ids, 40, 1) == [0] * 20:
                    return
            except (TimeoutError, OSError, serial.SerialException):
                continue
        raise RuntimeError("20 轴卸力未确认，请立即切断舵机电源")

    def _feedback_words(self, ids, offset, force=False):
        # Registers 56..70 are contiguous. A single bulk sample supplies each
        # observer tick's position, velocity and current without three bus trips.
        if force or time.monotonic() - self.feedback_time > 0.015 or not all(i in self.feedback for i in ids):
            blocks = self._read(ids, 56, 15)
            for i, block in zip(ids, blocks):
                status = (block >> 72) & 0xff  # register 65
                if status:
                    raise OSError(f"HD1910 ID {i} hardware fault 0x{status:02x}")
            self.feedback = dict(zip(ids, blocks))
            self.feedback_time = time.monotonic()
        return [(self.feedback[i] >> (8 * offset)) & 0xffff for i in ids]

    def sync_read_present_position(self, ids):
        return [(signed_word(v) - 2048) * STEP for v in self._feedback_words(ids, 0, force=True)]

    def read_present_position(self, motor_id):
        return self.sync_read_present_position([motor_id])[0]

    def sync_write_goal_position(self, ids, values):
        ticks = [2048 + round(v / STEP) for v in values]
        if any(not 0 <= v <= 4095 for v in ticks):
            raise ValueError("HD1910 target outside single-turn position range")
        self._write(ids, 42, 2, ticks)

    def check_position_mode(self, ids):
        modes = self.sync_read_operating_mode(ids)
        if any(mode not in (0, 4) for mode in modes):
            raise ValueError("HD1910 joints must use position mode 0 or supported PD mode 4")
        for i, low, high in zip(ids, self.sync_read_raw_min_position_limit(ids),
                               self.sync_read_raw_max_position_limit(ids)):
            if not 0 <= low < high <= 4095:
                raise ValueError(f"ID {i}: invalid single-turn limits {low}, {high}")

    @staticmethod
    def require_calibration():
        from neutral_offset import load_neutral_offsets, MOTOR_TO_ID
        if set(load_neutral_offsets()) != set(MOTOR_TO_ID):
            raise RuntimeError("Record all 20 HD1910 neutral offsets before enabling torque")

    def sync_write_torque_enable(self, ids, values):
        if any(values):
            active = [i for i, enable in zip(ids, values) if enable]
            self.require_calibration()
            self.check_position_mode(active)
            # Latch the current positions before enabling, avoiding stale power-up targets.
            self.sync_write_goal_position(active, self.sync_read_present_position(active))
        self._write(ids, 40, 1, values)

    def sync_read_present_velocity(self, ids):
        return [signed_word(v) for v in self._feedback_words(ids, 2)]

    def read_present_velocity(self, motor_id):
        return self.sync_read_present_velocity([motor_id])[0]

    def sync_read_present_current(self, ids):
        return [signed_word(v) for v in self._feedback_words(ids, 13)]

    def sync_read_present_input_voltage(self, ids):
        return self._read(ids, 62, 1)

    def read_present_input_voltage(self, motor_id):
        return self.sync_read_present_input_voltage([motor_id])[0]

    def sync_write_status_return_level(self, ids, levels):
        # HLS_2 reads reply at both EEPROM return levels. Sync writes never reply.
        if any(level != 1 for level in levels):
            raise ValueError("unsupported return level")

    def _baseline(self, ids):
        missing = [i for i in ids if i not in self.factory_p]
        if missing:
            values = self._read(missing, 21, 1)
            if not all(values):
                raise ValueError("zero EEPROM position gain")
            self.factory_p.update(zip(missing, values))
        return [self.factory_p[i] for i in ids]

    def sync_write_position_p_gain(self, ids, gains):
        self.require_calibration()
        # Relative software scale: 400 selects the joint's own EEPROM P.
        values = [round(g * p / 400) for g, p in zip(gains, self._baseline(ids))]
        if any(not 0 <= v <= 254 for v in values):
            raise ValueError("HD1910 RAM gain out of range")
        self._write(ids, 50, 1, values)

    def sync_read_position_p_gain(self, ids):
        return [round(v * 400 / p) for v, p in zip(self._read(ids, 50, 1), self._baseline(ids))]

    def sync_read_operating_mode(self, ids):
        return self._read(ids, 33, 1)

    def sync_read_raw_min_position_limit(self, ids):
        return self._read(ids, 9, 2)

    def sync_read_raw_max_position_limit(self, ids):
        return self._read(ids, 11, 2)

    def sync_read_min_position_limit(self, ids):
        return [(v - 2048) * STEP for v in self.sync_read_raw_min_position_limit(ids)]

    def sync_read_max_position_limit(self, ids):
        return [(v - 2048) * STEP for v in self.sync_read_raw_max_position_limit(ids)]

    def sync_read_torque_enable(self, ids):
        return self._read(ids, 40, 1)

    def sync_read_present_temperature(self, ids):
        return self._read(ids, 63, 1)

    def sync_read_hardware_error_status(self, ids):
        return self._read(ids, 65, 1)

    def sync_read_present_pwm(self, ids):
        return [-(v & 1023) if v & 1024 else v for v in self._read(ids, 60, 2)]
