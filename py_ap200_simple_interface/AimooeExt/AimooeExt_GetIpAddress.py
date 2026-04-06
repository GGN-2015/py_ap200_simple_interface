import ctypes
from ctypes import cdll

try:
    from .AimooeExt_Connect import I_ConnectionMethod
except:
    from AimooeExt_Connect import I_ConnectionMethod

def call_AimooeExt_GetIpAddress(dll:ctypes.CDLL, EI: I_ConnectionMethod) -> str:
    # Define function prototype
    AimooeExt_GetIpAddress = dll.AimooeExt_GetIpAddress
    AimooeExt_GetIpAddress.argtypes = [ctypes.c_int]  # 参数：枚举类型
    AimooeExt_GetIpAddress.restype = ctypes.c_uint   # 返回值：unsigned int

    # Execute the function
    result = AimooeExt_GetIpAddress(EI.value)
    result = result % (1 << 32)

    # Reconsturct the Ip Address
    addr_list = []
    for _ in range(4):
        addr_list.append(result & 0xFF)
        result >>= 8

    return ".".join(map(str, addr_list[::-1]))

if __name__ == "__main__":
    from AimooeExt_Init import call_AimooeExt_Init
    from AimooeExt_Exit import call_AimooeExt_Exit
    from AimooeExt_Connect import call_AimooeExt_Connect
    from AimooeExt_Connect import I_ConnectionMethod
    from AimooeExt_GetDeviceType import call_AimooeExt_GetDeviceType
    from Utils import DLL_PATH
    print(DLL_PATH)
    dll = cdll.LoadLibrary(DLL_PATH)

    print(call_AimooeExt_Init(dll))
    print(call_AimooeExt_Connect(dll, I_ConnectionMethod.I_USB))
    print(call_AimooeExt_GetDeviceType(dll))
    print(call_AimooeExt_GetIpAddress(dll, EI=I_ConnectionMethod.I_USB))
    print(call_AimooeExt_Exit(dll))
