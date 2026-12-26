import os
import platform
import struct
import sys

DIRNOW = os.path.dirname(os.path.abspath(__file__))
BIN_DIR = os.path.join(DIRNOW, "bin")
DLL_PATH = os.path.join(BIN_DIR, "AimooeExt_Interface2.3.4.dll")
TOOL_SAMPLE_DIR = os.path.join(DIRNOW, "AimToolsSample")


def _is_x86_64() -> bool:
    return struct.calcsize("P") == 8 and platform.machine().lower() in ("amd64", "x86_64", "x64")


def is_windows_x86_64() -> bool:
    return sys.platform == "win32" and _is_x86_64()


def is_linux_x86_64() -> bool:
    return sys.platform == "linux" and _is_x86_64()
