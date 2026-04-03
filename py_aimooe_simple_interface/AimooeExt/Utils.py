import os
import sys
import platform

DIRNOW = os.path.dirname(os.path.abspath(__file__))
BIN_DIR = os.path.join(DIRNOW, "bin")
DLL_PATH = os.path.join(BIN_DIR, "AimooeExt_Interface2.3.4.dll")
TOOL_SAMPLE_DIR = os.path.join(DIRNOW, "AimToolsSample")

if not os.path.isfile(DLL_PATH):
    raise FileNotFoundError("py_aimooe_simple_interface: dll not found.")

# Check if the system and ISA is windows and x86-64
def is_windows_x86_64() -> bool:
    is_windows = sys.platform.startswith("win")
    arch = platform.machine().lower()
    is_64bit = arch in ("amd64", "x86_64", "x64")    
    return is_windows and is_64bit
