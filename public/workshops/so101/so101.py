#!/usr/bin/env python3
"""so101 - short commands for the BHW SO-101 workshop.

Each command runs the official LeRobot 0.7.1 program with the ports and
calibration files filled in, and prints the full command it runs.

    so101 check       software and USB check; does not move a robot
    so101 ports       find which USB port is the leader and which the follower
    so101 calibrate   calibrate the connected arms (torque off, move by hand)
    so101 ids leader  new arm only: give the motors their IDs, one motor at a time
    so101 teleop      the follower copies the leader
    so101 record      teleoperate and save a 30 second take
    so101 replay      the follower repeats the latest take (or: so101 replay 2)

Everything is kept in the folder ~/so101 (override with SO101_HOME).
"""
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

LEROBOT = "0.7.1"
HOME = Path(os.environ.get("SO101_HOME", Path.home() / "so101"))
CONFIG = HOME / "config.json"
ROLES = ("follower", "leader")
LOOK = {"follower": "the arm with the gripper", "leader": "the arm with the handle"}


def say(text=""):
    print(text, flush=True)


def stop(text):
    say(f"\nSTOP: {text}")
    raise SystemExit(1)


def ask(text):
    try:
        return input(text).strip().lower()
    except (EOFError, KeyboardInterrupt):
        say()
        raise SystemExit(1)


def ports():
    from serial.tools import list_ports
    found = []
    for item in list_ports.comports():
        # USB controllers only: skip built-in and Bluetooth serial ports.
        if item.vid is None:
            continue
        found.append(item.device)
    return sorted(found)


def load():
    try:
        return json.loads(CONFIG.read_text())
    except (OSError, ValueError):
        return {}


def save(config):
    HOME.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(config, indent=2) + "\n")


def find_ports():
    """Ask which arm is on which port by unplugging one cable."""
    now = ports()
    if not now:
        stop("no USB controller found. Plug in the arm's USB cable (it must be a data cable) and its power supply.")
    config = {}
    if len(now) == 1:
        say(f"One arm found on {now[0]}.")
        answer = ask("Is it the leader (handle) or the follower (gripper)? Type l or f, then Enter: ")
        if answer[:1] not in ("l", "f"):
            stop("type l for leader or f for follower.")
        config["leader" if answer[:1] == "l" else "follower"] = now[0]
    elif len(now) == 2:
        say(f"Two arms found: {now[0]} and {now[1]}.")
        ask("Unplug the USB cable of the LEADER (the arm with the handle), then press Enter: ")
        left = ports()
        gone = [port for port in now if port not in left]
        if len(gone) != 1:
            stop("expected exactly one port to disappear. Plug both cables in and run: so101 ports")
        config["leader"] = gone[0]
        config["follower"] = next(port for port in now if port != gone[0])
        ask("Plug the leader back in, then press Enter: ")
    else:
        stop(f"found {len(now)} USB serial devices ({', '.join(now)}). Unplug everything except the two arms.")
    save(config)
    for role in ROLES:
        if role in config:
            say(f"  {role}: {config[role]}")
    return config


def port_of(role, config):
    """Return the saved port for a role; ask again if the saved port is gone."""
    present = ports()
    if config.get(role) not in present:
        config.clear()
        config.update(find_ports())
    if role not in config:
        stop(f"the {role} ({LOOK[role]}) is not connected.")
    return config[role]


def calibration(role):
    """Folder and ID of the calibration file. A single copied file keeps its name."""
    folder = HOME / "calibration" / role
    files = sorted(folder.glob("*.json"))
    return folder, files[0].stem if len(files) == 1 else role


def arm(role, config):
    folder, name = calibration(role)
    prefix = "robot" if role == "follower" else "teleop"
    return [f"--{prefix}.type=so101_{role}", f"--{prefix}.port={port_of(role, config)}",
            f"--{prefix}.id={name}", f"--{prefix}.calibration_dir={folder}"]


def need_power(config, *roles):
    """Stop early when the motors run on USB power only: they answer, but cannot hold torque."""
    from lerobot.motors import Motor, MotorNormMode
    from lerobot.motors.motors_bus import SerialMotorsBus
    for role in roles:
        port = port_of(role, config)
        volts = None
        try:
            bus = SerialMotorsBus(port, {f"m{i}": Motor(i, "sts3215", MotorNormMode.RANGE_M100_100) for i in range(1, 21)})
            bus.connect(handshake=False)
            for i in range(1, 21):
                if bus.ping(i) is not None:
                    volts = bus.read("Present_Voltage", f"m{i}", normalize=False) / 10
                    break
            bus.disconnect(disable_torque=False)
        except Exception:
            continue
        if volts is None:
            stop(f"no motor answers on the {role} ({port}). Check the motor power supply and the cable from the controller board to the first motor.")
        if volts < 6 and role == "follower":  # a leader is moved by hand and runs on 5 V
            stop(f"the {role}'s motors only get {volts:.1f} V. Plug in and switch on the motor power supply of this arm; the USB cable alone is not enough.")


def need_calibration(*roles):
    for role in roles:
        folder, name = calibration(role)
        if not (folder / f"{name}.json").exists():
            stop(f"the {role} is not calibrated yet. Run: so101 calibrate")


def run(program, arguments):
    HOME.mkdir(parents=True, exist_ok=True)
    say("\n> " + " ".join([program, *arguments]) + "\n")
    try:
        return subprocess.run([sys.executable, __file__, "_run", program, *arguments], cwd=HOME).returncode
    except KeyboardInterrupt:
        return 130


def accept_fitted(ports_in_use):
    """Let LeRobot work with the motors that are actually fitted.

    LeRobot expects six STS3215 motors with the IDs 1 to 6. Some SO-101 arms have
    another motor of the same Feetech family in one joint (for example an STS3250),
    or carry other IDs (for example 7 to 12 on the second arm of a pair). Same family
    means same registers and resolution, and the IDs keep the joint order, so both
    are accepted here instead of refused. Nothing is written to the motors.
    """
    from lerobot.motors import Motor, MotorNormMode
    from lerobot.motors.motors_bus import SerialMotorsBus
    original_ping, original_init = SerialMotorsBus.ping, SerialMotorsBus.__init__

    fitted = {}
    for port in ports_in_use:
        probe = SerialMotorsBus(port, {f"m{i}": Motor(i, "sts3215", MotorNormMode.RANGE_M100_100) for i in range(1, 21)})
        try:
            probe.connect(handshake=False)
            found = [i for i in range(1, 21) if original_ping(probe, i) is not None]
            probe.disconnect(disable_torque=False)
        except Exception:
            continue
        if len(found) == 6 and found != [1, 2, 3, 4, 5, 6]:
            fitted[port] = found
            say(f"Note: the motors on {port} have the IDs {found[0]} to {found[-1]}; using them in joint order.")

    def init(self, port, motors, calibration=None):
        if port in fitted and len(motors) == 6:
            for motor, number in zip(sorted(motors.values(), key=lambda item: item.id), fitted[port]):
                motor.id = number
        original_init(self, port, motors, calibration)

    def ping(self, motor, *args, **kwargs):
        found = original_ping(self, motor, *args, **kwargs)
        expected = self._model_number(self._get_motor_model(motor))
        if found is not None and found != expected and found in self._definition(motor).models.values():
            return expected
        return found

    original_scan = SerialMotorsBus._scan

    def scan(self, definition, *args, **kwargs):
        # Motor setup looks for one motor of the expected model: accept its family here too.
        found = original_scan(self, definition, *args, **kwargs)
        if len(self._models) == 1:
            expected = next(iter(self._models.values()))[0]
            family = definition.models.values()
            found = {number: expected if model in family else model for number, model in found.items()}
        return found

    SerialMotorsBus.__init__, SerialMotorsBus.ping, SerialMotorsBus._scan = init, ping, scan


def retry_firmware_reads(bus_class):
    """Retry only the read-only firmware handshake, never motor writes or motion."""
    original = bus_class.sync_read

    def sync_read(self, data_name, *args, **kwargs):
        if data_name.lower() not in ("firmware_major_version", "firmware_minor_version"):
            return original(self, data_name, *args, **kwargs)
        for attempt in range(3):
            try:
                return original(self, data_name, *args, **kwargs)
            except ConnectionError as error:
                if attempt == 2:
                    raise
                say(f"Transient firmware read error on {self.port}; retry {attempt + 1}/2: {error}")
                time.sleep(0.1)
    bus_class.sync_read = sync_read


def official(arguments):
    """Run the official LeRobot program in this Python."""
    program, *rest = arguments
    entry = next(item for item in importlib.metadata.entry_points(group="console_scripts") if item.name == program)
    try:
        command = entry.load()
    except (ImportError, OSError) as error:
        say(f"SOFTWARE ERROR: {error}")
        if os.name == "nt":
            say("Rerun the Windows workshop installer to repair native dependencies. Do not reset motor IDs.")
        return 78
    if not any(item in ("--help", "-h") for item in rest):
        from lerobot.motors.motors_bus import SerialMotorsBus
        retry_firmware_reads(SerialMotorsBus)
        accept_fitted([item.split("=", 1)[1] for item in rest if item.startswith(("--robot.port=", "--teleop.port="))])
    sys.argv = [program, *rest]
    try:
        return command()
    except ConnectionError as error:
        say(f"BUS ERROR: {error}")
        say("Stop. Support the arm and switch off motor power before checking cables. Do not change IDs for a communication error.")
        return 74


def takes():
    folder = HOME / "recordings"
    numbers = [int(path.name[5:]) for path in folder.glob("take-*") if path.name[5:].isdigit()]
    return folder, sorted(numbers)


def check(_):
    ok = True

    def line(name, passed, detail):
        nonlocal ok
        ok = ok and passed
        say(f"{'PASS ' if passed else 'CHECK'} | {name} | {detail}")

    say("so101 check - reads software and USB information only; does not move a robot\n")
    line("Python", sys.version_info[:2] == (3, 12), sys.version.split()[0])
    try:
        version = importlib.metadata.version("lerobot")
        line("LeRobot", version == LEROBOT, version)
    except importlib.metadata.PackageNotFoundError:
        line("LeRobot", False, "not installed")
    for module in ("torch", "lerobot.robots.so_follower", "lerobot.teleoperators.so_leader", "lerobot.datasets"):
        try:
            loaded = importlib.import_module(module)
            if module == "torch":
                assert loaded.ones(1).item() == 1
            line(module, True, "loads")
        except Exception as error:
            line(module, False, f"{type(error).__name__}: {error}")
    here = str(Path(sys.executable).parent)
    for program in ("lerobot-calibrate", "lerobot-teleoperate", "lerobot-record", "lerobot-replay"):
        installed = bool(shutil.which(program, path=here) or shutil.which(program))
        line(program, installed, "installed" if installed else "missing")
        if installed:
            try:
                entry = next(item for item in importlib.metadata.entry_points(group="console_scripts") if item.name == program)
                entry.load()
                line(f"{program} imports", True, "loads without connecting")
            except Exception as error:
                line(f"{program} imports", False, f"{type(error).__name__}: {error}")
    try:
        found = ports()
        line("USB controllers", True, ", ".join(found) if found else "none connected (normal before the workshop)")
        for port in found:
            if os.name == "posix" and not os.access(port, os.R_OK | os.W_OK):
                group = Path(port).group()
                line(f"Permission for {port}", False,
                     f"run: sudo usermod -aG {group} $USER   then sign out and sign in again")
    except Exception as error:
        line("USB controllers", False, f"{type(error).__name__}: {error}")
    say("\nSOFTWARE CHECK PASSED" if ok else "\nSETUP NEEDS ATTENTION - show the CHECK lines to the host")
    return 0 if ok else 1


def find(_):
    find_ports()
    return 0


def calibrate(arguments):
    config = load()
    present = ports()
    if not all(config.get(role) in present for role in config) or not config:
        config = find_ports()
    wanted = [role for role in ROLES if role in arguments] or [role for role in ROLES if role in config]
    say("\nCalibration switches the motors off. Hold the arm, move every joint to the middle,")
    say("press Enter, then move each joint slowly through its whole range and press Enter again.")
    say("Never force a joint.")
    for role in wanted:
        need_power(config, role)
        say(f"\n--- {role.upper()}: {LOOK[role]} ---")
        folder, name = calibration(role)
        saved = folder / f"{name}.json"
        if saved.exists():  # asked to calibrate: start fresh instead of offering the old file
            saved.replace(saved.with_suffix(".json.old"))
            say(f"The previous calibration is kept as {saved.name}.old")
        code = run("lerobot-calibrate", arm(role, config))
        if code:
            say(f"\nThe {role} was not saved.")
            if code == 78:
                say("Software failed to load. Run so101 check and rerun the installer. Do not change motor IDs.")
                return code
            if code == 74:
                say(f"Check the {role} power, USB cable and servo connectors with the host. Do not change IDs.")
                say(f"Then retry only this arm: so101 calibrate {role}")
                return code
            say("Read the error above. Check power and cables with the host. Do not change IDs on an assembled arm.")
            say("Same min and max? Move every joint through its range, the gripper too.")
            say(f"Then try again: so101 calibrate {role}")
            return code
    return 0


def ids(arguments):
    """Give the motors of a new arm their IDs, one motor at a time (official LeRobot setup)."""
    role = next((item for item in arguments if item in ROLES), None)
    if role is None:
        stop("say which arm: so101 ids leader   or   so101 ids follower")
    say("New motors all have the ID 1, so they are set one at a time.")
    say("Follow the prompts: connect only the named motor to the controller board, press Enter, repeat.")
    return run("lerobot-setup-motors", arm(role, load()))


def teleop(_):
    need_calibration(*ROLES)
    config = load()
    need_power(config, *ROLES)
    say("The follower will move. Keep hands clear. Park the arm, then press Ctrl+C to stop.")
    return run("lerobot-teleoperate", arm("follower", config) + arm("leader", config))


def record(_):
    need_calibration(*ROLES)
    config = load()
    need_power(config, *ROLES)
    folder, numbers = takes()
    number = (numbers[-1] if numbers else 0) + 1
    say(f"Recording take {number}: 30 seconds. Start and finish in the resting pose.")
    say("To finish sooner press the right arrow key.")
    code = run("lerobot-record", arm("follower", config) + arm("leader", config) + [
        f"--dataset.repo_id=local/take-{number}", f"--dataset.root={folder / f'take-{number}'}",
        "--dataset.single_task=Move the arm and return to the starting pose",
        "--dataset.num_episodes=1", "--dataset.episode_time_s=30", "--dataset.reset_time_s=0",
        "--dataset.fps=30", "--dataset.video=false", "--dataset.push_to_hub=false",
        "--dataset.no_stamp=true", "--play_sounds=false"])
    if code == 0:
        say(f"\nSaved take {number}. Replay it with: so101 replay")
    return code


def replay(arguments):
    need_calibration("follower")
    config = load()
    need_power(config, "follower")
    folder, numbers = takes()
    if not numbers:
        stop("no recording yet. Run: so101 record")
    number = int(arguments[0]) if arguments and arguments[0].isdigit() else numbers[-1]
    if number not in numbers:
        stop(f"take {number} does not exist. Saved takes: {', '.join(map(str, numbers))}")
    say(f"Replaying take {number}. The follower will move by itself. Put it in the resting pose and keep hands clear.")
    ask("Press Enter to start: ")
    return run("lerobot-replay", arm("follower", config) + [
        f"--dataset.repo_id=local/take-{number}", f"--dataset.root={folder / f'take-{number}'}",
        "--dataset.episode=0", "--play_sounds=false"])


COMMANDS = {"check": check, "ports": find, "ids": ids, "calibrate": calibrate, "teleop": teleop,
            "teleoperate": teleop, "record": record, "replay": replay}


def main():
    arguments = sys.argv[1:]
    if arguments[:1] == ["_run"]:
        return official(arguments[1:])
    if not arguments or arguments[0] not in COMMANDS:
        say(__doc__)
        return 0 if not arguments or arguments[0] in ("help", "-h", "--help") else 2
    return COMMANDS[arguments[0]](arguments[1:])


if __name__ == "__main__":
    raise SystemExit(main())
