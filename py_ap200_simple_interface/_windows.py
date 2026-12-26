import os
from ctypes import cdll

from . import AimooeExt as api


class WindowsBackend:
    def __init__(self):
        self.method = None
        self._dll = cdll.LoadLibrary(api.DLL_PATH)
        self._initialized = False
        self._initialize()

    def _initialize(self):
        if not self._initialized:
            if api.call_AimooeExt_Init(self._dll) != 1:
                raise RuntimeError("Can not initialize.")
            self._initialized = True

    def connect(self, method, ip):
        self._initialize()
        if api.call_AimooeExt_Connect(self._dll, method, *ip) != 1:
            self.disconnect()
            raise RuntimeError("Can not connect.")
        self.method = method

    def disconnect(self):
        self.method = None
        if self._initialized:
            self._initialized = False
            api.call_AimooeExt_Exit(self._dll)

    def get_device_type(self):
        return api.call_AimooeExt_GetDeviceType(self._dll)

    def get_ip_address(self):
        return api.call_AimooeExt_GetIpAddress(self._dll, self.method)

    def get_manufacture_info(self):
        ret, info = api.call_AimooeExt_GetManufactureInfo(self._dll, self.method)
        if ret != 1:
            raise RuntimeError("Can not get info.")
        return info

    def get_physical_address(self):
        ret, address = api.call_AimooeExt_GetPhysicalAddress(self._dll)
        if ret != 1:
            raise RuntimeError("Can not get address.")
        return address

    def read(self, path, names, encoding):
        if names:
            ret, info = api.call_AimooeExt_GetSpecificToolInfo(
                self._dll, self.method, path, names, encoding
            )
        else:
            # The DLL obtains a new hardware frame on each call.
            if not os.path.isdir(path):
                raise FileNotFoundError(f"{path} is not a directory.")
            ret, info = api.call_AimooeExt_GetDiscretePoints(self._dll, self.method)
            # The discrete-points entry point has no path argument.
            info["_ToolPath"] = os.path.join(path, "")
        if ret != 1:
            raise RuntimeError("Can not get info.")
        return info
