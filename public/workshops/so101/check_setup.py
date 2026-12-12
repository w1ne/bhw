#!/usr/bin/env python3
"""BHW SO-101 participant preflight. Reads software and port information only.

Run inside the workshop Python environment: python check_setup.py
This script does not open serial ports, configure motors or move a robot.
"""
import importlib
import importlib.metadata
from datetime import datetime, timezone
import json
import os
import platform
import shutil
import subprocess
import sys

EXPECTED_LEROBOT = "0.7.1"
EXPECTED_PYTHON = (3, 12)


def main():
    checks = []
    versions = {}
    commands_tested = []
    # Windows pipes otherwise default to a legacy code page. LeRobot help
    # contains Unicode; use UTF-8 only for these captured child processes.
    child_env = os.environ.copy()
    if os.name == "nt":
        child_env["PYTHONIOENCODING"] = "utf-8"
    child_encoding = "utf-8" if os.name == "nt" else None

    def add(name, passed, detail):
        checks.append({"check": name, "passed": bool(passed), "detail": str(detail)})

    add("Python", sys.version_info[:2] == EXPECTED_PYTHON, f"{platform.python_version()} (workshop uses Python 3.12.x)")
    for package in ("lerobot", "torch", "torchvision", "torchcodec", "rustypot", "pyserial"):
        try:
            value = importlib.metadata.version(package)
            versions[package] = value
            add(package, package != "lerobot" or value == EXPECTED_LEROBOT, value)
        except importlib.metadata.PackageNotFoundError:
            add(package, False, "Not installed in this Python environment")

    for module in ("torchvision", "torchcodec.decoders", "rustypot", "lerobot.robots.so_follower", "lerobot.teleoperators.so_leader"):
        try:
            importlib.import_module(module)
            add(module, True, "Import succeeded; no device opened")
        except Exception as error:
            add(module, False, f"{type(error).__name__}: {error}")

    try:
        requirements = subprocess.run([sys.executable, "-m", "pip", "check"], capture_output=True, text=True, timeout=45)
        commands_tested.append({"command": ["python", "-m", "pip", "check"], "returncode": requirements.returncode})
        add("Dependency compatibility", requirements.returncode == 0, (requirements.stdout or requirements.stderr).strip())
    except Exception as error:
        add("Dependency compatibility", False, str(error))

    for command in ("lerobot-info", "lerobot-calibrate", "lerobot-teleoperate", "lerobot-record", "lerobot-replay"):
        add(command, bool(shutil.which(command)), "Available" if shutil.which(command) else "Not on this environment's PATH")

    # --help exits while parsing arguments, before device construction or
    # connection. Do not remove --help or add a serial port to these checks.
    help_checks = (
        ("Follower calibration CLI", "lerobot-calibrate", ["--robot.type=so101_follower", "--help"],
         ("so101_follower", "--robot.port", "--robot.id", "--robot.calibration_dir")),
        ("Leader calibration CLI", "lerobot-calibrate", ["--teleop.type=so101_leader", "--help"],
         ("so101_leader", "--teleop.port", "--teleop.id", "--teleop.calibration_dir")),
        ("SO-101 teleoperation CLI", "lerobot-teleoperate", ["--robot.type=so101_follower", "--teleop.type=so101_leader", "--help"],
         ("so101_follower", "so101_leader", "--robot.port", "--teleop.port", "--robot.calibration_dir", "--teleop.calibration_dir")),
        ("SO-101 recording CLI", "lerobot-record", ["--robot.type=so101_follower", "--teleop.type=so101_leader", "--help"],
         ("--dataset.repo_id", "--dataset.root", "--dataset.single_task", "--dataset.num_episodes", "--dataset.episode_time_s", "--dataset.push_to_hub", "--dataset.no_stamp", "--dataset.video")),
        ("SO-101 replay CLI", "lerobot-replay", ["--robot.type=so101_follower", "--help"],
         ("--robot.port", "--robot.calibration_dir", "--dataset.repo_id", "--dataset.root", "--dataset.episode")),
    )
    for name, command, arguments, required_options in help_checks:
        executable = shutil.which(command)
        tested = {"command": [command, *arguments], "purpose": "help only; no device connection"}
        try:
            if not executable:
                raise FileNotFoundError(f"{command} is not on this environment's PATH")
            result = subprocess.run([executable, *arguments], capture_output=True, text=True,
                                    encoding=child_encoding, env=child_env, timeout=45)
            output = result.stdout + result.stderr
            missing = [option for option in required_options if option not in output]
            tested.update({"returncode": result.returncode, "missing_options": missing})
            passed = result.returncode == 0 and not missing
            detail = "Help loaded with the required SO-101 options; no hardware tested"
            if not passed:
                detail = f"exit={result.returncode}; missing options={missing}; {output[-2000:]}"
            add(name, passed, detail)
        except Exception as error:
            tested.update({"returncode": None, "error": f"{type(error).__name__}: {error}"})
            add(name, False, tested["error"])
        commands_tested.append(tested)

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        try:
            result = subprocess.run([ffmpeg, "-version"], capture_output=True, text=True, timeout=10)
            output = (result.stdout or result.stderr).splitlines()
            detail = output[0] if output else "No version output"
            versions["ffmpeg"] = detail
            commands_tested.append({"command": ["ffmpeg", "-version"], "returncode": result.returncode})
            add("FFmpeg", result.returncode == 0 and bool(output), detail)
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
    report = {
        "schema_version": 1,
        "guide": "BHW SO-101 / LeRobot 0.7.1",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "scope": "Software-only check. Serial-port metadata is listed, but no port is opened and no robot is operated.",
        "platform": platform.platform(),
        "os": platform.system(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "expected": {"python": "3.12.x", "lerobot": EXPECTED_LEROBOT},
        "versions": versions,
        "checks": checks,
        "commands_tested": commands_tested,
        "ports": ports,
        "software_check_passed": passed,
        "hardware_tested": False,
        "hardware_checks_not_performed": ["USB controller connection", "motor communication", "calibration", "teleoperation", "recording a physical demonstration", "replaying a physical demonstration", "gripper operation"],
    }
    if "--json" in sys.argv:
        print(json.dumps(report, indent=2))
    else:
        print("BHW SO-101 workshop - software preflight")
        print(f"{report['os']} / {report['architecture']} / Python {report['python']}")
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
