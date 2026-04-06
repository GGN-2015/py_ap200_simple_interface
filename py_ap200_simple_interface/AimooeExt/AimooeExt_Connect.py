import ctypes
from ctypes import cdll
from ctypes import c_int, c_ubyte

from enum import Enum

class I_ConnectionMethod(Enum):
    I_USB = 0
    I_ETHERNET = 1
    I_WIFI = 2

def call_AimooeExt_Connect(
    dll: ctypes.CDLL,
    EI_code: I_ConnectionMethod,
    ipa: int = 192,
    ipb: int = 168,
    ipc: int = 31,
    ipd: int = 10
) -> int:
    # Define function prototype
    AimooeExt_Connect = dll.AimooeExt_Connect
    # 参数类型：int, unsigned char, unsigned char, unsigned char, unsigned char
    AimooeExt_Connect.argtypes = [c_int, c_ubyte, c_ubyte, c_ubyte, c_ubyte]
    # 返回值类型：int
    AimooeExt_Connect.restype = c_int

    # Execute the function
    result = AimooeExt_Connect(EI_code.value, ipa, ipb, ipc, ipd)
    return int(result)

if __name__ == "__main__":
    from AimooeExt.AimooeExt_Init import call_AimooeExt_Init
    from AimooeExt.AimooeExt_Exit import call_AimooeExt_Exit
    from AimooeExt.Utils import DLL_PATH
    print(DLL_PATH)
    dll = cdll.LoadLibrary(DLL_PATH)

    print(call_AimooeExt_Init(dll))
    print(call_AimooeExt_Connect(dll, I_ConnectionMethod.I_USB))
    print(call_AimooeExt_Exit(dll))
