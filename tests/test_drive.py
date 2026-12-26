import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from py_ap200_simple_interface import AimooeExtDrive, I_ConnectionMethod as Method
from py_ap200_simple_interface import AimooeExt as api
from py_ap200_simple_interface.AimooeExt.Utils import TOOL_SAMPLE_DIR, is_linux_x86_64
from py_ap200_simple_interface._windows import WindowsBackend


class WindowsTests(unittest.TestCase):
    def test_empty_tool_list_reads_only_once_and_reconnects(self):
        with (
            patch("py_ap200_simple_interface._windows.cdll.LoadLibrary"),
            patch.object(api, "call_AimooeExt_Init", return_value=1) as init,
            patch.object(api, "call_AimooeExt_Connect", return_value=1),
            patch.object(api, "call_AimooeExt_Exit") as close,
            patch.object(api, "call_AimooeExt_GetSpecificToolInfo") as tools,
            patch.object(api, "call_AimooeExt_GetDiscretePoints", return_value=(1, {})) as points,
        ):
            backend = WindowsBackend()
            backend.connect(Method.I_USB, bytes(4))
            backend.read(TOOL_SAMPLE_DIR, [], "utf-8")
            tools.assert_not_called()
            points.assert_called_once()
            backend.disconnect()
            backend.disconnect()
            close.assert_called_once()
            backend.connect(Method.I_WIFI, bytes(4))
            self.assertEqual(init.call_count, 2)
            backend.disconnect()


@unittest.skipUnless(is_linux_x86_64(), "Linux SDK worker")
class LinuxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        root = Path(tmp.name)
        include = root / "include"
        lib = root / "lib"
        include.mkdir()
        lib.mkdir()
        source = Path(__file__).parent / "fake_sdk"
        (include / "AimPositionAPI.h").write_bytes((source / "AimPositionAPI.h").read_bytes())
        (include / "AimPositionDef.h").touch()
        subprocess.run([
            "g++", "-std=c++17", "-shared", "-fPIC", str(source / "sdk.cpp"),
            "-o", str(lib / "libAimPosition.so"),
        ], check=True)
        env = patch.dict(os.environ, AP200_SDK_DIR=str(root))
        env.start()
        cls.addClassCleanup(env.stop)
        subprocess.run([sys.executable, "-m", "py_ap200_simple_interface.build_linux"], check=True)

    def setUp(self):
        self.drive = AimooeExtDrive()
        self.addCleanup(self.drive.disconnect)
        self.assertIsNone(self.drive.get_connect_method())

    def test_connection_and_device_info(self):
        self.assertIs(self.drive, AimooeExtDrive())
        with self.assertRaises(RuntimeError):
            self.drive.get_device_type()
        for mode in Method:
            self.drive.reconnect(mode, "192.0.2.10")
            self.assertIs(self.drive.get_connect_method(), mode)
            self.assertEqual(self.drive.get_device_type(), "Standard")
            if mode == Method.I_ETHERNET:
                self.assertEqual(self.drive.get_ip_address(), "192.0.2.10")
            self.assertEqual(self.drive.get_physical_address(), "00:11:22:33:44:55")
            self.assertEqual(self.drive.get_manufacture_info(), {
                "Version": "v123", "Manufacture date": "2025-05-16",
            })

    def test_two_tools_one_read_and_stable_return_values(self):
        self.drive.connect(Method.I_USB)
        frame = self.drive.get_specific_tool_info(TOOL_SAMPLE_DIR, ["A", "missing", "B"])
        self.assertEqual(frame["_ToolPath"], TOOL_SAMPLE_DIR + "/")
        self.assertGreater(frame["_TimeCost"], 0)
        self.assertNotIn("missing", frame)
        self.assertEqual(frame["_DiscretePoints"], {"0": [6, 1, 1]})
        self.assertEqual(frame["A"]["MarkerCoordinates"],
                         {"0": [4, 1, 1], "1": [0, 0, 0], "2": [1, 1, 1], "3": [2, 1, 1]})
        for name in ("A", "B"):
            tool = frame[name]
            self.assertEqual(tool["Origin"], [0, 0, 800])
            self.assertEqual(tool["Tooltip"], [0, 100, 0])
            self.assertEqual(tool["Rotation"], [1, 0, 0])
            self.assertEqual(tool["qRotation"], [0, 0, 0, 1])
            self.assertEqual(tool["MeanError"], 0.25)
            self.assertEqual(tool["RMSError"], 0.125)
            self.assertEqual(tool["rMatrix"], [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
        # The fixture records marker index, hardware read count and directory load count.
        second = self.drive.get_specific_tool_info(TOOL_SAMPLE_DIR, ["A"])
        self.assertEqual(second["A"]["MarkerCoordinates"]["0"], [4, 2, 1])
        all_points = self.drive.get_specific_tool_info(TOOL_SAMPLE_DIR, [])["_DiscretePoints"]
        self.assertEqual(len(all_points), 7)
        self.assertEqual(all_points["0"], [0, 3, 1])
        self.assertEqual(frame["_DiscretePoints"]["0"], [6, 1, 1])
        unseen = self.drive.get_specific_tool_info(TOOL_SAMPLE_DIR, ["missing"])
        self.assertEqual(len(unseen["_DiscretePoints"]), 7)

    def test_errors_and_recovery(self):
        with self.assertRaises(ValueError):
            self.drive.connect(Method.I_ETHERNET)
        with self.assertRaises(ValueError):
            self.drive.connect(Method.I_ETHERNET, "1.2.3.256")
        with self.assertRaisesRegex(RuntimeError, "CONNECT_ERROR"):
            self.drive.connect(Method.I_ETHERNET, "192.0.2.99")
        self.assertIsNone(self.drive.get_connect_method())
        self.drive.connect(Method.I_ETHERNET, "192.0.2.98")
        with self.assertRaisesRegex(RuntimeError, "reconnect"):
            self.drive.get_specific_tool_info(".", [])
        self.assertIsNone(self.drive.get_connect_method())
        self.drive.connect(Method.I_ETHERNET, "192.0.2.97")
        with self.assertRaisesRegex(RuntimeError, "NOT_REFLASH"):
            self.drive.get_specific_tool_info(".", [])
        self.drive.reconnect(Method.I_ETHERNET, "192.0.2.96")
        self.assertEqual(self.drive.get_specific_tool_info(".", [])["_DiscretePoints"]["0"], [0, 2, 0])
        self.drive.reconnect(Method.I_ETHERNET, "192.0.2.95")
        self.assertEqual(self.drive.get_specific_tool_info(".", ["A"])["_DiscretePoints"], {})

    def test_missing_worker(self):
        with tempfile.TemporaryDirectory() as empty, patch.dict(os.environ, AP200_SDK_DIR=empty):
            with self.assertRaisesRegex(FileNotFoundError, "build_linux"):
                self.drive.connect(Method.I_USB)
