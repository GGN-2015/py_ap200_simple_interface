import ctypes
from ctypes import cdll

def call_AimooeExt_Init(dll:ctypes.CDLL) -> int:

    # Define function prototype
    AimooeExt_Init = dll.AimooeExt_Init
    AimooeExt_Init.restype = ctypes.c_int  # Return type: int

    # Execute the function
    result = AimooeExt_Init()
    return int(result)

if __name__ == "__main__":
    from Utils import DLL_PATH
    print(DLL_PATH)
    dll = cdll.LoadLibrary(DLL_PATH)
    print(call_AimooeExt_Init(dll))
