#!/bin/sh
# BHW SO-101 workshop: one-line install for macOS and Linux.
#   curl -LsSf https://bhw.hu/workshops/so101/install.sh | sh
# Installs uv, then LeRobot 0.7.1 with Python 3.12 in its own folder, then the
# short `so101` command. Linux may need administrator rights for build tools.
set -eu
BASE="${SO101_BASE:-https://bhw.hu/workshops/so101}"
export PATH="$HOME/.local/bin:$PATH"

if ! command -v uv >/dev/null 2>&1; then
  echo "== Installing uv (Python package manager)"
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi

# evdev builds a native extension on Linux. A desktop Ubuntu installation
# can have Python 3.12 but no Python.h, compiler, or Linux UAPI headers.
# Use uv's own Python (with headers), not the system Python.
set --
if [ "$(uname -s)" = Linux ]; then
  linux_build_ready() {
    printf '#include <linux/input.h>\n#include <linux/input-event-codes.h>\n#include <linux/uinput.h>\n' |
      cc -E -x c - >/dev/null 2>&1
  }
  if ! linux_build_ready; then
    echo "== Installing Linux build prerequisites"
    if command -v apt-get >/dev/null 2>&1; then
      if [ "$(id -u)" -eq 0 ]; then
        apt-get update </dev/null
        apt-get install -y build-essential linux-libc-dev </dev/null
      elif command -v sudo >/dev/null 2>&1; then
        echo "Ubuntu/Debian may ask for your administrator password."
        sudo apt-get update </dev/null
        sudo apt-get install -y build-essential linux-libc-dev </dev/null
      else
        echo "Install build-essential and linux-libc-dev as an administrator, then rerun the installer." >&2
        exit 1
      fi
    else
      echo "Install a C compiler and Linux userspace headers for your distribution, then rerun the installer." >&2
      exit 1
    fi
    if ! linux_build_ready; then
      echo "Linux compiler/header check failed. Show this message to the workshop host." >&2
      exit 1
    fi
  fi
  set -- --managed-python
fi

echo "== Installing LeRobot 0.7.1 (a few minutes, about 2 GB)"
uv tool install --force "$@" --python 3.12 --torch-backend cpu "lerobot[core_scripts,feetech]==0.7.1"

echo "== Installing the so101 command"
BIN="$(uv tool dir --bin)"
PYTHON="$(uv tool dir)/lerobot/bin/python"
mkdir -p "$HOME/.so101" "$BIN"
curl -LsSf "$BASE/so101.py" -o "$HOME/.so101/so101.py"
printf '#!/bin/sh\nexec "%s" "%s" "$@"\n' "$PYTHON" "$HOME/.so101/so101.py" > "$BIN/so101"
chmod +x "$BIN/so101"
uv tool update-shell >/dev/null 2>&1 || true

echo
if ! "$BIN/so101" check; then
  echo "Installation finished, but the setup check failed. Resolve the CHECK lines, then run so101 check again." >&2
  exit 1
fi
echo
echo "Done. Open a NEW terminal, then type: so101"
