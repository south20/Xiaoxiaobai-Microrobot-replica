"""Board selection shared by services, SSH utilities and the motion loop."""
import os
from pathlib import Path

RADXA = os.getenv("XIAOXIAOBAI_BOARD", "").lower() == "zero3w" or Path("/etc/xiaoxiaobai-zero3w").is_file()
MOTOR_UART = os.environ.get("XIAOXIAOBAI_SERIAL_PORT", "/dev/ttyS2")

# AIC3X uses the SBC for all audio output, including cloud replies.
AIC3X_AUDIO = RADXA and Path("/etc/xiaoxiaobai-aic3x-audio").is_file()
