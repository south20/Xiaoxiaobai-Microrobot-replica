"""Transport selected on the robot, including for remotely launched diagnostic tools."""
from hardware_profile import RADXA

if RADXA:
    from hd1910 import HD1910 as MotorDriver
else:
    from rustypot import Xl330PyController as MotorDriver
