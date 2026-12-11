#!/usr/bin/env python3
"""BHW SO-101 participant preflight. Reads software and port information only.

Run inside the workshop Python environment: python check_setup.py
This script does not open serial ports, configure motors or move a robot.
"""
import importlib
import importlib.metadata
import json
import platform
import shutil
import subprocess
import sys

EXPECTED_LEROBOT = "0.7.1"


def main():
    checks = []

    def add(name, passed, detail):
        checks.append({"check": name, "passed": bool(passed), "detail": str(detail)})

    add("Python", sys.version_info >= (3, 12), platform.python_version())
    for package in ("lerobot", "torch", "torchvision", "torchcodec", "rustypot", "pyserial"):
        try:
            value = importlib.metadata.version(package)
            add(package, package != "lerobot" or value == EXPECTED_LEROBOT, value)
        except importlib.metadata.PackageNotFoundError:
            add(package, False, "Not installed in this Python environment")

    for module in ("torchvision", "torchcodec.decoders", "rustypot", "lerobot.robots.so_follower", "lerobot.teleoperators.so_leader"):
        try:
            importlib.import_module(module)
            add(module, True, "Import succeeded; no device connected")
        except Exception as error:
            add(module, False, f"{type(error).__name__}: {error}")

    try:
        requirements = subprocess.run([sys.executable, "-m", "pip", "check"], capture_output=True, text=True, timeout=45)
        add("Dependency compatibility", requirements.returncode == 0, (requirements.stdout or requirements.stderr).strip())
    except Exception as error:
        add("Dependency compatibility", False, str(error))

    for command in ("lerobot-info", "lerobot-calibrate", "lerobot-teleoperate"):
        add(command, bool(shutil.which(command)), "Available" if shutil.which(command) else "Not on this environment's PATH")

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        try:
            result = subprocess.run([ffmpeg, "-version"], capture_output=True, text=True, timeout=10)
            add("FFmpeg", result.returncode == 0, (result.stdout or result.stderr).splitlines()[0])
        except Exception as error:
            add("FFmpeg", False, str(error))
    else:
        add("FFmpeg", False, "Not found. Run: conda install -c conda-forge ffmpeg")

    ports = []
    try:
        from serial.tools import list_ports
        ports = [{"port": item.device, "description": item.description} for item in list_ports.comports()]
        add("Serial enumeration", True, f"{len(ports)} ports found; zero is normal with no controller connected")
    except Exception as error:
        add("Serial enumeration", False, f"{type(error).__name__}: {error}")

    passed = all(item["passed"] for item in checks)
    report = {"guide": "BHW SO-101 / LeRobot 0.7.1", "platform": platform.platform(), "checks": checks, "ports": ports, "software_check_passed": passed, "hardware_tested": False}
    if "--json" in sys.argv:
        print(json.dumps(report, indent=2))
    else:
        print("BHW SO-101 workshop - software preflight")
        print("This check does not connect to motors or move a robot.\n")
        for item in checks:
            print(f"{'PASS' if item['passed'] else 'CHECK'} | {item['check']} | {item['detail']}")
        if ports:
            print("\nVisible serial ports:")
            for item in ports:
                print(f"  {item['port']}: {item['description']}")
        print("\nSOFTWARE CHECK PASSED" if passed else "SETUP NEEDS ATTENTION - show the CHECK lines to the host")
        print("The host must approve the actual robot, software compatibility and calibration before operation.")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
