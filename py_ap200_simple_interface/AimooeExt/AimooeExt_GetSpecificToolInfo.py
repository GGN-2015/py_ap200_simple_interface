import ctypes
from ctypes import cdll
import os
import json

try:
    from .AimooeExt_Connect import I_ConnectionMethod
except:
    from AimooeExt_Connect import I_ConnectionMethod

def has_non_ascii(s: str) -> bool:
    for char in s:
        if ord(char) > 127 or ord(char) < 0:
            return True
    return False

def call_AimooeExt_GetSpecificToolInfo(
    dll: ctypes.CDLL,
    EI: I_ConnectionMethod,
    toolpath: str,
    toolname_list: list[str],
    path_encoding="utf-8"
) -> tuple[int, dict]:
    str_max_len = 65536
    
    if not os.path.isdir(toolpath):
        raise FileNotFoundError("{toolpath} is not an available path.")
    
    if has_non_ascii(toolpath):
        raise ValueError(f"path {toolpath} has non ascii character.")

    if not toolpath.endswith(os.sep):
        toolpath += os.sep

    # Define function prototype
    AimooeExt_GetSpecificToolInfo = dll.AimooeExt_GetSpecificToolInfo
    AimooeExt_GetSpecificToolInfo.argtypes = [
        ctypes.c_int,
        ctypes.c_char_p,
        ctypes.c_char_p,
        ctypes.c_char_p,
        ctypes.c_int
    ]

    # 返回类型用 None
    AimooeExt_GetSpecificToolInfo.restype = None

    # Convert Python strings to C-style bytes
    toolpath_c = toolpath.encode(path_encoding)
    toolname_list_c = "$".join(toolname_list).encode(path_encoding)

    while True:
        # Allocate buffer to receive string
        store_buffer = ctypes.create_string_buffer(str_max_len)

        # Execute the function (void 无返回值)
        AimooeExt_GetSpecificToolInfo(
            EI.value,
            toolpath_c,
            toolname_list_c,
            store_buffer,
            str_max_len
        )
        
        # 按照你库的规则，默认调用成功 result=1
        result = 1

        # Convert buffer to Python string
        info_str = store_buffer.value.decode('utf-8', errors='ignore')
        
        # Check if string ends with $ (end marker)
        if info_str.rstrip().endswith("$"):
            break
        
        # Double buffer size if not complete
        str_max_len <<= 1

    # Erase $ at the end
    if info_str.rstrip().endswith("$"):
        info_str = info_str.rstrip()[:-1]

    # Can not find '$', failed.
    else:
        return 0, dict()

    # Get Dict
    dict_data = json.loads(info_str)
    return int(result), dict_data

if __name__ == "__main__":
    from AimooeExt_Init import call_AimooeExt_Init
    from AimooeExt_Exit import call_AimooeExt_Exit
    from AimooeExt_Connect import call_AimooeExt_Connect
    from AimooeExt_Connect import I_ConnectionMethod
    from Utils import DLL_PATH, TOOL_SAMPLE_DIR
    print(DLL_PATH)
    dll = cdll.LoadLibrary(DLL_PATH)

    print(call_AimooeExt_Init(dll))
    print(call_AimooeExt_Connect(dll, I_ConnectionMethod.I_USB))
    
    # 调用示例
    ret, info = call_AimooeExt_GetSpecificToolInfo(
        dll,
        EI=I_ConnectionMethod.I_USB,
        toolpath=os.path.relpath(TOOL_SAMPLE_DIR, os.getcwd()),
        toolname_list=["BONE-1"]
    )
    print(ret)
    print(info)

    print(call_AimooeExt_Exit(dll))
