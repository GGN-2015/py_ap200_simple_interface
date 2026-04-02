import os
DIRNOW = os.path.dirname(os.path.abspath(__file__))
BIN_DIR = os.path.join(DIRNOW, "bin")
DLL_PATH = os.path.join(BIN_DIR, "AimooeExt_Interface2.3.4.dll")
TOOL_SAMPLE_DIR = os.path.join(DIRNOW, "AimToolsSample")

if not os.path.isfile(DLL_PATH):
    raise FileNotFoundError("py_aimooe_simple_interface: dll not found.")
