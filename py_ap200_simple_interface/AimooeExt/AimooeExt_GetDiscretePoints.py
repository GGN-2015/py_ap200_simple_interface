import ctypes
from ctypes import cdll
import json
from typing import Any

try:
    from .AimooeExt_Connect import I_ConnectionMethod
except:
    from AimooeExt_Connect import I_ConnectionMethod

def call_AimooeExt_GetDiscretePoints(
    dll: ctypes.CDLL,
    EI: I_ConnectionMethod
) -> tuple[int, dict[str, Any]]:
    str_max_len = 65536

    # 函数原型定义
    AimooeExt_GetDiscretePoints = dll.AimooeExt_GetDiscretePoints
    AimooeExt_GetDiscretePoints.argtypes = [
        ctypes.c_int,      # EI
        ctypes.c_char_p,   # store_str
        ctypes.c_int       # str_max_len
    ]
    AimooeExt_GetDiscretePoints.restype = None  # void 返回

    while True:
        # 分配缓冲区
        store_buffer = ctypes.create_string_buffer(str_max_len)

        # 调用函数
        AimooeExt_GetDiscretePoints(
            EI.value,
            store_buffer,
            str_max_len
        )
        result = 1  # void 默认成功

        # 转字符串
        info_str = store_buffer.value.decode('utf-8', errors='ignore')

        # 判断是否完整（结尾 $）
        if info_str.rstrip().endswith("$"):
            break

        # 缓冲区不够，自动翻倍
        str_max_len <<= 1

    # 去掉结尾的 $
    if info_str.rstrip().endswith("$"):
        info_str = info_str.rstrip()[:-1]

    return int(result), json.loads(info_str)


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

    # 调用函数
    ret, info = call_AimooeExt_GetDiscretePoints(dll, EI=I_ConnectionMethod.I_USB)
    print(ret, info)

    print(call_AimooeExt_Exit(dll))
