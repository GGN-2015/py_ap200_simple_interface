import ctypes
from ctypes import cdll

def call_AimooeExt_Exit(dll:ctypes.CDLL) -> int:
    # Define function prototype
    AimooeExt_Exit = dll.AimooeExt_Exit
    AimooeExt_Exit.restype = ctypes.c_int  # Return type: int

    # Execute the function
    result = AimooeExt_Exit()
    return int(result)

if __name__ == "__main__":
    from AimooeExt_Init import call_AimooeExt_Init
    from Utils import DLL_PATH
    print(DLL_PATH)
    dll = cdll.LoadLibrary(DLL_PATH)

    print(call_AimooeExt_Init(dll))
    print(call_AimooeExt_Exit(dll))
