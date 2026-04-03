# py_aimooe_simple_interface
a simple interface package for aimooe AP-200.

## Installation

This package can only be installed under windows10/11 and x86-64 ISA.

```bash
# 1. download whl file from github
# see https://github.com/GGN-2015/py_aimooe_simple_interface/releases
curl -L -O "https://github.com/GGN-2015/py_aimooe_simple_interface/releases/download/0.1.2/py_aimooe_simple_interface-0.1.2-py3-none-any.whl"

# 2. install whl file by pip
pip install py-aimooe-simple-interface-<version_info>.whl
```

## Usage

```python
from py_aimooe_simple_interface import AimooeExtDrive, I_ConnectionMethod

# Initialize AimooeExtDrive
drive = AimooeExtDrive()

# Connect Methods
# Select from I_USB, I_ETHERNET and I_WIFI
connect_method = I_ConnectionMethod.I_WIFI

# USB:
if connect_method == I_ConnectionMethod.I_USB:
    drive.connect(I_ConnectionMethod.I_USB)

# Ethernets:
#     An IP address should be given for ethernet connection
#     before connecting device with ethernet, you need to confirm that
#     your ethernet adaptor is in the same IP address segment with the device
#     and shutdown all proxy service on your computer which may affect the connection
if connect_method == I_ConnectionMethod.I_ETHERNET:
    drive.connect(I_ConnectionMethod.I_ETHERNET, "192.168.1.10")

# Wifi:
#     The wifi name of Aimooe Device is `AimPosition-XXXXXX`
#     The password of that wireless connection is `aimooe8888`
if connect_method == I_ConnectionMethod.I_WIFI:
    drive.connect(I_ConnectionMethod.I_WIFI)

# Some basic information
print(drive.get_connect_method())
print(drive.get_device_type())
print(drive.get_ip_address())
print(drive.get_manufacture_info())
print(drive.get_physical_address())

# BONE-1 is a specific tool
# path and toolname should not contain special characters
print(drive.get_specific_tool_info("./py_aimooe_simple_interface/AimooeExt/AimToolsSample/", ["BONE-1"]))

# You can and must reconnect after exit before next use
drive.exit()
```
