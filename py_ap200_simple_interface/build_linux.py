"""Build the local Linux driver against the installed AimPosition SDK."""

import os
from pathlib import Path
import subprocess
import tempfile

from .AimooeExt.Utils import TOOL_SAMPLE_DIR, is_linux_x86_64


def sdk_dir():
    default = Path.home() / ".local/share/py-ap200-simple-interface"
    return Path(os.environ.get("AP200_SDK_DIR", default)).expanduser().resolve()


def worker_path(root):
    return root / "ap200-worker-v1"


def _lib_dir(root):
    return root / "lib" if (root / "lib/libAimPosition.so").is_file() else root


def worker_env(root):
    # RUNPATH of the executable alone does not locate indirect OpenCV dependencies.
    env = os.environ.copy()
    paths = [str(_lib_dir(root)), env.get("LD_LIBRARY_PATH")]
    env["LD_LIBRARY_PATH"] = os.pathsep.join(p for p in paths if p)
    return env


def build():
    if not is_linux_x86_64():
        raise SystemExit("Build the AP-200 worker on Linux x86-64.")
    root = sdk_dir()
    lib = _lib_dir(root)
    candidates = (root / "include", root / "include/aimooe_core", root)
    include = next((p for p in candidates if (p / "AimPositionAPI.h").is_file()), root)
    for path in (lib / "libAimPosition.so", include / "AimPositionAPI.h", include / "AimPositionDef.h"):
        if not path.is_file():
            raise SystemExit(f"Missing {path}. Set AP200_SDK_DIR to your AimPosition Linux SDK directory.")

    target = worker_path(root)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        output = Path(tmp) / target.name
        try:
            subprocess.run([
                os.environ.get("CXX", "g++"), "-std=c++17", "-O2", "-pthread",
                "-I", str(include), str(Path(__file__).with_name("linux_driver.cpp")),
                "-L", str(lib), "-lAimPosition", f"-Wl,-rpath-link,{lib}", "-o", str(output),
            ], check=True)
            subprocess.run([str(output), "--check", TOOL_SAMPLE_DIR + "/"],
                           check=True, env=worker_env(root), timeout=15)
        except (OSError, subprocess.SubprocessError) as exc:
            raise SystemExit(f"AP-200 build or SDK check failed: {exc}") from exc
        output.replace(target)
    print(f"Installed {target}")


if __name__ == "__main__":
    build()
