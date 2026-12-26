import ctypes
from ctypes import cdll

def call_AimooeExt_GetDeviceType(dll:ctypes.CDLL) -> str:

    # Define function prototype
    AimooeExt_GetDeviceType = dll.AimooeExt_GetDeviceType
    AimooeExt_GetDeviceType.restype = ctypes.c_int  # Return type: int

    # Execute the function
    result = int(AimooeExt_GetDeviceType())
    return device_type_name(result)


def device_type_name(result: int) -> str:
    if result == 0:
        return "Basic"
    elif result == 1:
        return "Standard"
    elif result == 2:
        return "AP-400 Industry"
    elif result == 3:
        return "Lite"
    elif result == 4:
        return "Ultimate"
    elif result == 100:
        return "None"
    else:
        return "Unknown"

if __name__ == "__main__":
    from AimooeExt_Init import call_AimooeExt_Init
    from AimooeExt_Exit import call_AimooeExt_Exit
    from AimooeExt_Connect import call_AimooeExt_Connect
    from AimooeExt_Connect import I_ConnectionMethod
    from Utils import DLL_PATH
    print(DLL_PATH)
    dll = cdll.LoadLibrary(DLL_PATH)

    print(call_AimooeExt_Init(dll))
    print(call_AimooeExt_Connect(dll, I_ConnectionMethod.I_USB))
    print(call_AimooeExt_GetDeviceType(dll))
    print(call_AimooeExt_Exit(dll))
