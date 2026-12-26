# py_ap200_simple_interface

Python 3.10+ interface for the Aimooe AP-200 on **Windows and Linux x86-64**.
Both platforms expose `AimooeExtDrive` and `I_ConnectionMethod` with the same
synchronous calls and result dictionaries. Use a 64-bit Python interpreter.

[中文 Linux 安装说明](https://github.com/GGN-2015/py_ap200_simple_interface/blob/main/docs/linux-zh.md)

## Installation

Install from PyPI in your Python environment. Linux support starts with 0.2.0.

```bash
python -m pip install --upgrade "py-ap200-simple-interface>=0.2.0"
```

To install a local checkout, run `python -m pip install .` from the project root.
On Linux, complete the SDK setup below before connecting to the camera.

### Windows 10 / 11 x86-64

The package includes the existing AimPosition 2.3.4 DLLs. For USB, install
the device driver supplied with your AP-200. If loading the DLL fails, check
the x64 Microsoft Visual C++ runtime and the camera driver installation.

### Linux x86-64

Use a glibc-based system and the **AimPosition Linux x86-64 SDK**. A Windows
DLL cannot be used on Linux. Obtain the matching Linux headers, shared library
and OpenCV runtime from [Aimooe](https://www.aimooe.com/ziliaoxiazai.html).
The SDK is installed separately. This package does not download or redistribute
the Linux SDK. The reference build is API-V2.3.5 for Linux (2025-01-20),
with OpenCV 4.7.0 and libusb 1.0. The [reference SDK layout](https://github.com/FaaiqMastyaga/aimooe_ros2/tree/5497b5223eed95d163943f1f482a3708c57a2f1c/aimooe_core)
shows the files used for the compatibility check. ROS is not required.

The 0.2.0 Linux backend has been checked with SDK initialization, sample tool
loading and simulated frames. Live tracking on an AP-200 still needs hardware
validation. See the [latency example](https://github.com/GGN-2015/py_ap200_simple_interface/blob/main/examples/measure_latency.py)
for measuring calls on your setup.

1. Install a C++17 compiler and runtime dependencies. These commands are for Ubuntu and Debian.

   ```bash
   sudo apt-get install g++ libusb-1.0-0 zlib1g
   ```

2. Put the SDK files in a writable directory. The default is
   `~/.local/share/py-ap200-simple-interface`. To use a different directory,
   set `AP200_SDK_DIR` in **both** the build and application environments.
   Put all files directly in the directory or use the following layout.

   ```text
   $AP200_SDK_DIR/
   ├── include/
   │   ├── AimPositionAPI.h
   │   └── AimPositionDef.h
   └── lib/
       ├── libAimPosition.so
       └── libopencv_core.so.407
   ```

   Use the OpenCV build that matches the SDK. If copying a symbolic link, also
   copy its target. The SDK library and headers must be from the same release.

3. Build the native worker once using the Python environment from the install step.

   ```bash
   # Only set this variable when using a custom SDK directory.
   export AP200_SDK_DIR="$HOME/aimposition-sdk"
   python -m py_ap200_simple_interface.build_linux
   ```

   The command compiles the worker into the SDK directory, initializes the SDK,
   and loads the bundled sample tool directory. This check needs no camera.
   Rebuild after changing the SDK or upgrading the Python package. Keep the
   shared libraries in place at runtime. No global library path changes are needed.

4. For Ethernet, set the host adapter to the same subnet as the camera and pass
   the camera's IPv4 address. For Wi-Fi, join the camera's `AimPosition-XXXXXX`
   network first. For USB, check the device with `lsusb` and grant your account
   access using a device-specific udev rule. See the
   [Linux guide](https://github.com/GGN-2015/py_ap200_simple_interface/blob/main/docs/linux-zh.md)
   for a permissions example and troubleshooting.

## Usage

This example uses the installed sample tools, so it also works outside this repository.
Replace the address and tool directory for your device. Only tools visible in the
current frame are included in the result.

```python
from importlib.resources import files
from py_ap200_simple_interface import AimooeExtDrive, I_ConnectionMethod

tool_dir = str(files("py_ap200_simple_interface") / "AimooeExt" / "AimToolsSample")
drive = AimooeExtDrive()
drive.connect(I_ConnectionMethod.I_ETHERNET, "192.168.31.10")
# Alternatively, use one of the following connections.
# drive.connect(I_ConnectionMethod.I_USB)
# drive.connect(I_ConnectionMethod.I_WIFI)

try:
    print(drive.get_connect_method())
    print(drive.get_device_type())
    print(drive.get_ip_address())
    print(drive.get_manufacture_info())
    print(drive.get_physical_address())

    frame = drive.get_specific_tool_info(tool_dir, ["BONE-1"])
    if "BONE-1" in frame:
        print(frame["BONE-1"]["Origin"], frame["BONE-1"]["rMatrix"])
    print(frame["_DiscretePoints"], frame["_TimeCost"])

    # A separate frame with all detected points and no tool matching.
    print(drive.get_specific_tool_info(tool_dir, [])["_DiscretePoints"])
finally:
    drive.disconnect()
```

Use `drive.reconnect(method, ip)` to reconnect or switch interfaces. The IP
argument is required only for Ethernet. Repeated constructors share one session.
Use ASCII paths and tool IDs for compatibility with the Windows DLL. The optional
`path_encoding` argument defaults to `"utf-8"`.

### Sampling and latency

On Linux a local worker owns the SDK for the lifetime of the connection.
Python exchanges binary data with it over a private Unix socket. This isolates
native USB faults and does not require a server, ROS, or an additional computer.
Each call reads one frame for all requested tools. The worker retries only
`AIMOOE_NOT_REFLASH` up to five times with a 1 ms pause. An empty tool list
skips tool matching. The worker caches tool files, so reconnect after editing
files in the same directory. A lost worker raises `RuntimeError` and clears
the connection. Check the camera and reconnect before reading again.

`_TimeCost` measures elapsed seconds inside the Python call, including waiting,
matching and conversion. It cannot measure the age of a camera frame. Measure
latency and tracking accuracy on your camera, firmware and transport before
relying on a particular sampling rate.

### Return value of `drive.get_specific_tool_info`

| Key | Value |
| --- | --- |
| `_ToolPath` | Selected tool directory. |
| `_DiscretePoints` | Unassigned XYZ points, keyed by string indices. |
| `_TimeCost` | Elapsed call time in seconds. |
| `<tool_name>` | Data for each recognized tool, as described below. |

| Tool field | Value |
| --- | --- |
| `MeanError`, `RMSError` | Error measurements returned by the SDK. |
| `Origin` | Tool origin in camera coordinates, in mm. |
| `Tooltip` | Tool tip in camera coordinates, or the origin if no tip is defined. |
| `Rotation` | Rotation vector in radians. |
| `rMatrix` | 3 × 3 rotation matrix from tool coordinates to camera coordinates. |
| `qRotation` | Quaternion in `[x, y, z, w]` order. |
| `MarkerCoordinates` | Camera coordinates keyed by marker index in the tool file. An occluded marker can appear as `[0, 0, 0]`. |

The following frame was captured with the Windows implementation.

```
{
	'_ToolPath': './py_ap200_simple_interface/AimooeExt/AimToolsSample/\\', 
	'BONE-1': {
		'MeanError': 0.1138331070542336, 
		'RMSError': 0.0003674850158859, 
		'Origin': [-137.575927734375, 120.42643737792969, 793.1155395507812], 
		'Tooltip': [-137.575927734375, 120.42643737792969, 793.1155395507812], 
		'Rotation': [2.061613082885742, 1.6536511182785034, -0.4304990470409393], 
		'qRotation': [0.7492992877960205, 0.601024329662323, -0.1564661413431168, 0.2298665046691895], 
		'rMatrix': [
			[0.2285761088132858, 0.9726269245147705, 0.0418308153748512], 
			[0.828761637210846, -0.1718621850013733, -0.5325575470924377], 
			[-0.5107907056808472, 0.1563977003097534, -0.8453594446182251]
		], 
		'MarkerCoordinates': {
			'0': [-132.94031926182967, 137.4289669332182, 782.6069181107938], 
			'1': [-164.12739196778332, 120.93405919807722, 791.4971644346351], 
			'2': [-115.37230320753432, 126.89401508498568, 790.1637162115628], 
			'3': [-137.8636773243661, 96.44871350623225, 808.1944560570211]
		}
	}, 
	'_DiscretePoints': {
		'0': [-144.17166590597648, -200.3791638982969, 1135.5793169583249], 
		'1': [-198.36308760690474, -156.32112285976535, 1102.102245959862], 
		'2': [-150.24065470212915, -126.80431827909578, 1094.3467438475025]
	}, 
	'_TimeCost': 0.006980419158935547
}
```
