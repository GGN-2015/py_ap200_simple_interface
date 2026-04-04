from ctypes import cdll
from typing import Any, Optional
import atexit
import time

try:
    from . import AimooeExt
    from .AimooeExt import I_ConnectionMethod, is_windows_x86_64
except:
    import AimooeExt
    from AimooeExt import I_ConnectionMethod, is_windows_x86_64

class AimooeExtDrive:
    _instance = None

    @classmethod
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            self = super().__new__(cls)
            cls._instance = self
        return cls._instance
    
    def __init__(self) -> None:
        if not is_windows_x86_64():
            raise OSError("Only amd64 and windows system are supported.")

        # Do not initialize twice
        if hasattr(self, "_connect_method"):
            return
        self._connect_method = None
        self._dll = cdll.LoadLibrary(AimooeExt.DLL_PATH)

        # Try to initialize
        ret = AimooeExt.call_AimooeExt_Init(self._dll)
        if ret != 1:
            raise RuntimeError("Can not initialize.")
    
    def get_connect_method(self) -> Optional[AimooeExt.I_ConnectionMethod]:
        return self._connect_method
    
    # The same with connect
    def reconnect(self, _connect_method:AimooeExt.I_ConnectionMethod, _ip_addr:Optional[str]=None):
        self.connect(_connect_method, _ip_addr)

    def connect(self, _connect_method:AimooeExt.I_ConnectionMethod, _ip_addr:Optional[str]=None):
        if self._connect_method is not None:
            self.disconnect()

        # Do clean up when exit
        atexit.register(self._clean_up)

        # _ip_addr must given when I_ETHERNET
        self._connect_method = _connect_method
        self._ip_addr = _ip_addr
        if self._connect_method == I_ConnectionMethod.I_ETHERNET:
            if self._ip_addr is None:
                raise ValueError("")

        # unpack _ip_addr
        ipa, ipb, ipc, ipd = 192, 168, 31, 10
        if self._ip_addr is not None:
            ipa, ipb, ipc, ipd = map(int, self._ip_addr.split("."))

        ret = AimooeExt.call_AimooeExt_Connect(
            self._dll, self._connect_method, ipa, ipb, ipc, ipd)

        if ret != 1:
            self._connect_method = None
            raise RuntimeError("Can not connect.")

    # Real Exit, Do not call this manually
    def _clean_up(self):
        AimooeExt.call_AimooeExt_Exit(self._dll)

    def disconnect(self):
        self._connect_method = None

    def get_device_type(self) -> str:
        if self._connect_method is None:
            raise RuntimeError("Connect first.")
        return AimooeExt.call_AimooeExt_GetDeviceType(self._dll)
    
    def get_ip_address(self) -> str:
        if self._connect_method is None:
            raise RuntimeError("Connect first.")
        return AimooeExt.call_AimooeExt_GetIpAddress(
            self._dll, self._connect_method)

    def get_manufacture_info(self) -> dict[str, str]:
        if self._connect_method is None:
            raise RuntimeError("Connect first.")
        
        ret, info = AimooeExt.call_AimooeExt_GetManufactureInfo(
            self._dll, self._connect_method)
        if ret != 1:
            raise RuntimeError("Can not get info.")
        return info

    def get_physical_address(self) -> str:
        if self._connect_method is None:
            raise RuntimeError("Connect first.")
        ret, info = AimooeExt.call_AimooeExt_GetPhysicalAddress(self._dll)
        if ret != 1:
            raise RuntimeError("Can not get address.")
        return info

    def get_specific_tool_info(self, 
        tool_path:str, tool_list:list[str], path_encoding:str="utf-8") -> dict[str, Any]:
        begin_time = time.time()

        if self._connect_method is None:
            raise RuntimeError("Connect first.")
        ret, info = AimooeExt.call_AimooeExt_GetSpecificToolInfo(
            self._dll, self._connect_method, tool_path, tool_list, path_encoding)
        
        if len(tool_list) == 0:
            ret, info = AimooeExt.call_AimooeExt_GetDiscretePoints(
                self._dll, self._connect_method)

        if ret != 1:
            raise RuntimeError("Can not get info.")
        
        end_time = time.time()
        info["_TimeCost"] = end_time - begin_time
        return info

if __name__ == "__main__":
    import os
    DIRNOW = os.path.dirname(os.path.abspath(__file__))
    drive = AimooeExtDrive()
    drive.connect(I_ConnectionMethod.I_USB)

    print(drive.get_connect_method())
    print(drive.get_device_type())
    print(drive.get_ip_address())
    print(drive.get_manufacture_info())
    print(drive.get_physical_address())

    print(drive.get_specific_tool_info(
        os.path.relpath(
            os.path.join(DIRNOW, "AimooeExt", "AimToolsSample"),
            os.getcwd()
        ), []))
    drive.disconnect()
