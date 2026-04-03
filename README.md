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
drive.connect(I_ConnectionMethod.I_USB)

# Some basic information
print(drive.get_connect_method())
print(drive.get_device_type())
print(drive.get_ip_address())
print(drive.get_manufacture_info())
print(drive.get_physical_address())

# BONE-1 is a specific tool
# path should not contain special characters
print(drive.get_specific_tool_info("./py_aimooe_simple_interface/AimooeExt/AimToolsSample/", ["BONE-1"]))

# You can reconnect after exit
drive.exit()
```
