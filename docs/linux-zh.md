# AP-200 的 Linux x86-64 安装与验证

需要 64 位 Python 3.10 或更高版本、glibc、支持 C++17 的编译器，以及与设备固件匹配的 AimPosition Linux x86-64 开发包。Linux 后端沿用厂商的工具识别算法，直接连接 AP-200，无需 Windows 主机或 ROS。

## 1. 安装当前项目

Linux 后端从 0.2.0 开始提供。以下命令适用于 Ubuntu 和 Debian。

```bash
sudo apt-get install g++ libusb-1.0-0 zlib1g python3-venv
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade "py-ap200-simple-interface>=0.2.0"
```

如需从源码安装，可在仓库根目录将最后一条命令改为 `python -m pip install .`。

## 2. 准备 Linux SDK

向[艾目易技术支持](https://www.aimooe.com/ziliaoxiazai.html)索取 Linux x86-64 开发包及对应的 OpenCV 运行库。项目没有捆绑 Linux SDK，也不会自动下载二进制文件。验证使用的是 [aimooe_ros2 中存放的 Linux SDK](https://github.com/FaaiqMastyaga/aimooe_ros2/tree/5497b5223eed95d163943f1f482a3708c57a2f1c/aimooe_core)，其版本报告为 `API-V2.3.5 for Linux / Opencv4.7.0 update version / 2025-1-20`。该仓库是第三方来源，正式部署时请核对厂商版本。官网列出的 V233 未经本项目验证。

将以下四个文件放到同一个可写目录。也可以按开发包惯例，将头文件放在 `include/` 或 `include/aimooe_core/`，动态库放在 `lib/`。

| 文件 | 用途 |
| --- | --- |
| `AimPositionAPI.h` | SDK 函数声明 |
| `AimPositionDef.h` | SDK 类型和数据布局 |
| `libAimPosition.so` | Linux x86-64 版定位库 |
| `libopencv_core.so.407` | 参考版本依赖的 OpenCV 4.7 动态库 |

头文件与动态库要来自同一版本。复制符号链接时也要复制它指向的文件。其他版本的 OpenCV 不能只靠改名代替。

默认 SDK 目录是 `~/.local/share/py-ap200-simple-interface`。如使用自定义目录，在构建和每次运行应用前都要设置同一个 `AP200_SDK_DIR`。以下示例使用 `~/aimposition-sdk`。

```bash
export AP200_SDK_DIR="$HOME/aimposition-sdk"
python -m py_ap200_simple_interface.build_linux
```

构建命令会编译本地采集程序，调用 SDK 初始化函数并加载随库安装的示例工具目录。看到 SDK 版本和 `Installed .../ap200-worker-v1` 表示自检通过。自检不要求连接相机。更新 SDK 或 Python 包后重新构建。保留动态库和采集程序，运行时无需启动后台服务。

## 3. 连接设备

- **以太网**。电脑有线网卡应与 AP-200 位于同一网段。传入设备的实际 IPv4 地址。建议先用这一方式验证。
- **Wi-Fi**。先在系统中连上设备的 `AimPosition-XXXXXX` 无线网络，再调用 `drive.connect(I_ConnectionMethod.I_WIFI)`。
- **USB**。执行 `lsusb` 确认设备可见，检查当前账号是否有相应 USB 节点的读写权限。虚拟机或 WSL 需要先把设备接入 Linux 环境。

如果桌面 Linux 的 USB 权限不足，可请管理员将以下规则保存为 `/etc/udev/rules.d/70-ap200.rules`。仅当 `lsusb` 显示的设备 ID 为 `0d7d:0100` 时才原样使用，否则替换成实际值。此规则将访问权限授予当前本地登录用户。

```text
SUBSYSTEM=="usb", ATTR{idVendor}=="0d7d", ATTR{idProduct}=="0100", TAG+="uaccess"
```

执行 `sudo udevadm control --reload-rules` 后重新插拔设备。无图形界面的主机可由管理员通过专用用户组授予权限。

## 4. 读取工具位姿

```python
from importlib.resources import files
from py_ap200_simple_interface import AimooeExtDrive, I_ConnectionMethod

path = str(files("py_ap200_simple_interface") / "AimooeExt" / "AimToolsSample")
drive = AimooeExtDrive()
drive.connect(I_ConnectionMethod.I_ETHERNET, "192.168.31.10")
try:
    print(drive.get_device_type())
    points = drive.get_specific_tool_info(path, [])
    print(points["_DiscretePoints"])
    frame = drive.get_specific_tool_info(path, ["BONE-1"])
    if "BONE-1" in frame:
        print(frame["BONE-1"]["Origin"], frame["BONE-1"]["rMatrix"])
finally:
    drive.disconnect()
```

使用自己的工具时，同时替换目录和工具名称。工具名称取自 `.aimtool` 文件第一行。未识别到的工具不会出现在返回字典中。工具列表为空时只采一帧，返回全部标记点。Linux 会复用同一目录中已加载的工具，原地修改文件后调用 `reconnect` 重新加载。

## 5. 检查延迟和异常

0.2.0 已通过 Linux SDK 初始化、示例工具目录加载和模拟帧测试，实机追踪仍待验证。在已安装本项目的 Python 环境中，从仓库根目录运行以下命令。仅通过 PyPI 安装时，可单独下载[延迟测试脚本](https://github.com/GGN-2015/py_ap200_simple_interface/blob/main/examples/measure_latency.py)并调整路径。将 IP、工具目录和名称替换为实机配置。可多次使用 `--tool`，省略时只测离散点。

```bash
python examples/measure_latency.py --ethernet 192.168.31.10 --directory ./AimTools --tool BONE-1
python examples/measure_latency.py --usb
```

比较两个系统时请使用相同设备、固件、连接方式、工具和采样次数。输出的 P50、P95、P99 是调用耗时分位数。该接口没有提供硬件曝光时间或帧编号，调用次数不能用于推断独立帧率。实机验收还应对比静态位姿、动态追踪、遮挡、丢失后恢复和长时间运行的表现。

| 现象 | 排查方法 |
| --- | --- |
| 找不到 `ap200-worker-v1` | 确认应用与构建命令使用同一个 SDK 目录和账号，重新运行构建命令。 |
| 找不到动态库 | 对可信 SDK 执行 `LD_LIBRARY_PATH="$AP200_SDK_DIR/lib:$AP200_SDK_DIR" ldd "$AP200_SDK_DIR/ap200-worker-v1"`，检查 `not found`。 |
| 连接报错或采集进程退出 | 排查供电、网段、USB 权限和设备独占情况。修复后调用 `reconnect`。 |
| `AIMOOE_NOT_REFLASH` | 该次读取没有取得更新数据。Linux 在首次读取后最多再试 5 次，每次间隔 1 ms。这个限制不包含 SDK 内部阻塞时间。 |
| 目录能加载但没有位姿 | 先传入空列表确认可见标记点，检查工具名称、几何形状和遮挡情况。 |

在 Linux 上，采集程序与 Python 通过本地 Unix 套接字通信，不开放网络端口。连接阶段等待回复最多 15 秒，其余请求为 5 秒。超时或进程退出会清理连接并抛出 `RuntimeError`。再次读取前需重新连接。
