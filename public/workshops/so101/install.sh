#!/bin/sh
# BHW SO-101 workshop: one-line install for macOS and Linux.
#   curl -LsSf https://bhw.hu/workshops/so101/install.sh | sh
# Installs uv, then LeRobot 0.7.1 with Python 3.12 in its own folder, then the
# short `so101` command. Nothing needs administrator rights.
set -eu
BASE="${SO101_BASE:-https://bhw.hu/workshops/so101}"
export PATH="$HOME/.local/bin:$PATH"

if ! command -v uv >/dev/null 2>&1; then
  echo "== Installing uv (Python package manager)"
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi

echo "== Installing LeRobot 0.7.1 (a few minutes, about 2 GB)"
uv tool install --force --python 3.12 --torch-backend cpu "lerobot[core_scripts,feetech]==0.7.1"

echo "== Installing the so101 command"
BIN="$(uv tool dir --bin)"
PYTHON="$(uv tool dir)/lerobot/bin/python"
mkdir -p "$HOME/.so101" "$BIN"
curl -LsSf "$BASE/so101.py" -o "$HOME/.so101/so101.py"
printf '#!/bin/sh\nexec "%s" "%s" "$@"\n' "$PYTHON" "$HOME/.so101/so101.py" > "$BIN/so101"
chmod +x "$BIN/so101"
uv tool update-shell >/dev/null 2>&1 || true

echo
"$BIN/so101" check || true
echo
echo "Done. Open a NEW terminal, then type: so101"
