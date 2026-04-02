import ctypes
from ctypes import cdll

def call_AimooeExt_GetPhysicalAddress(dll: ctypes.CDLL) -> tuple[int, str]:
    str_max_len = 20

    # Define function prototype
    AimooeExt_GetPhysicalAddress = dll.AimooeExt_GetPhysicalAddress
    AimooeExt_GetPhysicalAddress.argtypes = [ctypes.c_char_p, ctypes.c_int]
    AimooeExt_GetPhysicalAddress.restype = ctypes.c_int

    # Allocate buffer to receive string
    store_buffer = ctypes.create_string_buffer(str_max_len)

    # Execute the function
    result = AimooeExt_GetPhysicalAddress(store_buffer, str_max_len)

    # Convert buffer to Python string
    address_str = store_buffer.value.decode('utf-8', errors='ignore')

    return int(result), address_str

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
    
    ret, address = call_AimooeExt_GetPhysicalAddress(dll)
    print(ret, address)

    print(call_AimooeExt_Exit(dll))
