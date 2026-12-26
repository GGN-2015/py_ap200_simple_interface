"""Python side of the private, local AimPosition worker protocol (Linux x86-64)."""

import os
import socket
import struct
import subprocess

from .AimooeExt.AimooeExt_GetDeviceType import device_type_name
from .build_linux import sdk_dir, worker_env, worker_path


_POINT = struct.Struct("<3d")
_TOOL = struct.Struct("<200s24fi")
_ERRORS = {
    -1: "AIMOOE_ERROR",
    1: "AIMOOE_CONNECT_ERROR",
    2: "AIMOOE_NOT_CONNECT",
    3: "AIMOOE_READ_FAULT",
    4: "AIMOOE_WRITE_FAULT",
    5: "AIMOOE_NOT_REFLASH",
    6: "AIMOOE_INITIAL_FAIL",
    7: "AIMOOE_HANDLE_IS_NULL",
}


def _xyzw(q, matrix):
    # Some Linux builds populate Qoxyz scalar-first despite the header comment.
    # Compare both interpretations to Rto, including rotations close to 180 degrees.
    def error(x, y, z, w):
        expected = (
            1 - 2 * (y*y + z*z), 2 * (x*y - z*w), 2 * (x*z + y*w),
            2 * (x*y + z*w), 1 - 2 * (x*x + z*z), 2 * (y*z - x*w),
            2 * (x*z - y*w), 2 * (y*z + x*w), 1 - 2 * (x*x + y*y),
        )
        return sum(abs(a - b) for a, b in zip(expected, matrix))

    shifted = q[1:] + q[:1]
    return list(shifted if error(*shifted) < error(*q) else q)


def _decode_frame(data, path, encoding):
    # One packet: marker count, XYZ triples, then tool records and marker indices.
    count, = struct.unpack_from("<i", data)
    if not 0 <= count <= 200 or len(data) < 4 + count * _POINT.size:
        raise RuntimeError("Invalid marker count from the AP-200 worker.")
    pos = 4 + _POINT.size * count
    points = [list(p) for p in _POINT.iter_unpack(data[4:pos])]
    used = set()
    result = {"_ToolPath": path}
    while pos < len(data):
        name, *values, n = _TOOL.unpack_from(data, pos)
        pos += _TOOL.size
        if not 0 <= n <= 200:
            raise RuntimeError("Invalid tool point count from the AP-200 worker.")
        indices = struct.unpack_from(f"<{n}i", data, pos)
        pos += n * 4
        coordinates = {}
        for i, index in enumerate(indices):
            if index == -1:  # Windows represents an occluded marker with a zero triple.
                coordinates[str(i)] = [0, 0, 0]
                continue
            if not 0 <= index < count:
                raise RuntimeError("Invalid marker index from the AP-200 worker.")
            coordinates[str(i)] = points[index]
            used.add(index)
        name = name.split(b"\0", 1)[0].decode(encoding)
        result[name] = {
            "MeanError": values[0],
            "RMSError": values[1],
            "Origin": values[2:5],
            "Tooltip": values[5:8],
            "Rotation": values[8:11],
            "qRotation": _xyzw(values[11:15], values[15:24]),
            "rMatrix": [values[15:18], values[18:21], values[21:24]],
            "MarkerCoordinates": coordinates,
        }
    remaining = (p for i, p in enumerate(points) if i not in used)
    result["_DiscretePoints"] = {str(i): p for i, p in enumerate(remaining)}
    return result


class LinuxBackend:
    def __init__(self):
        self.method = None
        self._process = None
        self._socket = None
        self._config = None
        self._buffer = memoryview(bytearray(65536))

    def connect(self, method, ip):
        root = sdk_dir()
        worker = worker_path(root)
        if not worker.is_file():
            raise FileNotFoundError(
                f"Missing {worker}. Set AP200_SDK_DIR and run "
                "python -m py_ap200_simple_interface.build_linux"
            )
        # SOCK_SEQPACKET preserves message boundaries. The SDK may write to stdout.
        self._socket, child = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        try:
            with child:
                fd = child.fileno()
                self._process = subprocess.Popen(
                    [str(worker), str(fd)], pass_fds=(fd,), env=worker_env(root), stdout=2
                )
            self._socket.settimeout(15)
            reply = self._request(b"C" + bytes([method.value]) + ip, "connect")
            device, = struct.unpack("<i", reply)
            self._device_type = device_type_name(device)
            self._socket.settimeout(5)
            self.method = method
        except BaseException:
            self.disconnect()
            raise

    def disconnect(self):
        self.method = None
        self._config = None
        if self._socket is not None:
            self._socket.close()  # EOF lets the worker close its SDK handle.
            self._socket = None
        if self._process is not None:
            try:
                self._process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait()
            self._process = None

    def _request(self, packet, operation):
        if len(packet) > len(self._buffer):
            raise ValueError("AP-200 tool configuration too large.")
        try:
            self._socket.send(packet)
            size = self._socket.recv_into(self._buffer)
            if size < 4:
                raise ConnectionError("SDK worker exited")
        except OSError as exc:
            self.disconnect()
            raise RuntimeError(
                f"AP-200 {operation} failed ({exc}). Check SDK dependencies, "
                "device connection and USB permissions, then reconnect."
            ) from exc
        except KeyboardInterrupt:
            # A pending reply must never be mistaken for the next frame.
            self.disconnect()
            raise
        code, = struct.unpack_from("<i", self._buffer)
        if code:
            if code in (2, 7):  # SDK no longer has a connection or a valid handle.
                self.disconnect()
            raise RuntimeError(f"AP-200 {operation}: {_ERRORS.get(code, 'SDK error')} ({code})")
        return self._buffer[4:size]

    def get_device_type(self):
        return self._device_type

    def get_ip_address(self):
        return ".".join(map(str, self._request(b"I", "read IP")))

    def get_physical_address(self):
        return bytes(self._request(b"A", "read MAC")).decode("ascii")

    def get_manufacture_info(self):
        data = self._request(b"M", "read manufacture info")
        year, month, day = struct.unpack_from("<HBB", data)
        return {
            "Version": bytes(data[4:]).split(b"\0", 1)[0].decode("utf-8", "replace"),
            "Manufacture date": f"{year}-{month:02d}-{day}",
        }

    def read(self, path, names, encoding):
        if not path:
            raise FileNotFoundError("Empty tool directory.")
        directory = os.path.join(os.path.abspath(path), "")
        config = (directory, tuple(names), encoding)
        if config != self._config:
            if not os.path.isdir(directory):
                raise FileNotFoundError(f"{path} is not a directory.")
            if len(names) > 50:
                raise ValueError("At most 50 tools may be requested.")
            fields = [s.encode(encoding) for s in (directory, *names)]
            if any(not s or b"\0" in s for s in fields) or any(len(s) >= 200 for s in fields[1:]):
                raise ValueError("Invalid AP-200 tool path or name.")
            self._config = None
            self._request(b"T" + b"\0".join(fields) + b"\0", "load tools")
            self._config = config
        return _decode_frame(self._request(b"F", "read frame"), os.path.join(path, ""), encoding)
