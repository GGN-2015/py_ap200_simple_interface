"""Measure synchronous AP-200 calls from an installed package on either platform."""

import argparse
from importlib.resources import files
from math import ceil
from time import perf_counter_ns

from py_ap200_simple_interface import AimooeExtDrive, I_ConnectionMethod


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    transport = parser.add_mutually_exclusive_group(required=True)
    transport.add_argument("--ethernet", metavar="IP")
    transport.add_argument("--usb", action="store_true")
    transport.add_argument("--wifi", action="store_true")
    samples = files("py_ap200_simple_interface") / "AimooeExt" / "AimToolsSample"
    parser.add_argument("--directory", default=str(samples))
    parser.add_argument("--tool", action="append", default=[], help="Repeat for multiple tool IDs.")
    parser.add_argument("--samples", type=int, default=1000)
    args = parser.parse_args()
    if args.samples < 1:
        parser.error("--samples must be positive")

    drive = AimooeExtDrive()
    if args.ethernet:
        drive.connect(I_ConnectionMethod.I_ETHERNET, args.ethernet)
    else:
        drive.connect(I_ConnectionMethod.I_USB if args.usb else I_ConnectionMethod.I_WIFI)

    times = []
    hits = dict.fromkeys(args.tool, 0)
    try:
        for _ in range(20):
            drive.get_specific_tool_info(args.directory, args.tool)
        for _ in range(args.samples):
            start = perf_counter_ns()
            frame = drive.get_specific_tool_info(args.directory, args.tool)
            times.append((perf_counter_ns() - start) / 1e6)
            for name in hits:
                hits[name] += name in frame
    finally:
        drive.disconnect()

    times.sort()
    print(f"{len(times)} calls after 20 warm-up calls")
    for percentile in (50, 95, 99, 100):
        elapsed = times[ceil(len(times) * percentile / 100) - 1]
        print(f"P{percentile} {elapsed:.3f} ms")
    for name, count in hits.items():
        print(f"{name} detected in {count}/{len(times)} calls")


if __name__ == "__main__":
    main()
