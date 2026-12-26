import atexit
import os
import threading
import time
from ipaddress import IPv4Address
from typing import Any, Optional

from .AimooeExt import I_ConnectionMethod
from .AimooeExt.Utils import is_linux_x86_64, is_windows_x86_64


def _make_backend():
    if is_windows_x86_64():
        from ._windows import WindowsBackend

        return WindowsBackend()
    if is_linux_x86_64():
        from ._linux import LinuxBackend

        return LinuxBackend()
    raise OSError("Aimooe AP-200 requires Windows or Linux with x86-64 Python.")


class AimooeExtDrive:
    """One device session per process, shared by all callers."""

    _instance = None
    _lock = threading.RLock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                self = super().__new__(cls)
                self._backend = _make_backend()
                atexit.register(self.disconnect)
                cls._instance = self
            return cls._instance

    def get_connect_method(self) -> Optional[I_ConnectionMethod]:
        with self._lock:
            return self._backend.method

    def reconnect(self, _connect_method: I_ConnectionMethod, _ip_addr: Optional[str] = None):
        self.connect(_connect_method, _ip_addr)

    def connect(self, _connect_method: I_ConnectionMethod, _ip_addr: Optional[str] = None):
        if not isinstance(_connect_method, I_ConnectionMethod):
            raise TypeError("Expected an I_ConnectionMethod.")
        if _connect_method == I_ConnectionMethod.I_ETHERNET and _ip_addr is None:
            raise ValueError("Ethernet requires the device's IPv4 address.")
        ip = IPv4Address(_ip_addr if _ip_addr is not None else "192.168.31.10")
        with self._lock:
            if self._backend.method is not None:
                self._backend.disconnect()
            self._backend.connect(_connect_method, ip.packed)

    def disconnect(self):
        with self._lock:
            self._backend.disconnect()

    def _connected(self):
        if self._backend.method is None:
            raise RuntimeError("Connect first.")
        return self._backend

    def get_device_type(self) -> str:
        with self._lock:
            return self._connected().get_device_type()

    def get_ip_address(self) -> str:
        with self._lock:
            return self._connected().get_ip_address()

    def get_manufacture_info(self) -> dict[str, str]:
        with self._lock:
            return self._connected().get_manufacture_info()

    def get_physical_address(self) -> str:
        with self._lock:
            return self._connected().get_physical_address()

    def get_specific_tool_info(
        self, tool_path: str, tool_list: list[str], path_encoding: str = "utf-8"
    ) -> dict[str, Any]:
        start = time.perf_counter()
        with self._lock:
            info = self._connected().read(os.fspath(tool_path), tool_list, path_encoding)
        info["_TimeCost"] = time.perf_counter() - start
        return info
