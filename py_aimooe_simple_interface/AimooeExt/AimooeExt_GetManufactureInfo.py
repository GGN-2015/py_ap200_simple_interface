import ctypes
from ctypes import cdll

try:
    from .AimooeExt_Connect import I_ConnectionMethod
except:
    from AimooeExt_Connect import I_ConnectionMethod

def call_AimooeExt_GetManufactureInfo(dll: ctypes.CDLL, EI: I_ConnectionMethod) -> tuple[int, dict[str, str]]:
    str_max_len = 1024
    
    # Define function prototype
    AimooeExt_GetManufactureInfo = dll.AimooeExt_GetManufactureInfo
    AimooeExt_GetManufactureInfo.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
    AimooeExt_GetManufactureInfo.restype = ctypes.c_int

    while True:
        # Allocate buffer to receive string (核心：创建字符串缓冲区)
        store_buffer = ctypes.create_string_buffer(str_max_len)

        # Execute the function
        result = AimooeExt_GetManufactureInfo(EI.value, store_buffer, str_max_len)

        # Convert buffer to Python string
        info_str = store_buffer.value.decode('utf-8', errors='ignore')
        
        # Error
        if result != 1:
            info_str = ""
            break

        # Check & double buffer
        if info_str.rstrip().endswith("$"):
            break
        str_max_len <<= 1

    # Erase $ at the end
    if info_str.rstrip().endswith("$"):
        info_str = info_str.rstrip()[:-1]

    # Get Dict Info
    info = dict()
    for line in info_str.split("\n"):
        if line.find(":") != -1:
            lpart, rpart = line.split(":", maxsplit=1)
            lpart = lpart.strip()
            rpart = rpart.strip()
            info[lpart] = rpart

    return int(result), info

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
    
    ret, info = call_AimooeExt_GetManufactureInfo(dll, EI=I_ConnectionMethod.I_USB)
    print(ret, info)

    print(call_AimooeExt_Exit(dll))
