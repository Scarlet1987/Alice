#!/bin/bash
# Alice install — one path: gather, prep, install.
#   ./install-alice.sh           install to ~/alice-workbench
#   ./install-alice.sh --check   gather + prep only, change nothing
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="${ALICE_HOME:-$HOME/alice-workbench}"

echo "1. Gather — what this computer has"
for tool in python3 curl; do
  command -v "$tool" >/dev/null && echo "   $tool: ok" || { echo "   $tool: MISSING — install it first"; exit 1; }
done
command -v ollama >/dev/null && echo "   ollama: ok" || echo "   ollama: not found — Alice needs it for the model; install from ollama.com, then rerun"
python3 "$SRC/hardware_id.py" | sed 's/^/   graphics: /'

echo "2. Prep — where Alice will live"
echo "   $DEST (your saves and password file are never overwritten)"
[ "${1:-}" = "--check" ] && { echo "Check only — nothing changed."; exit 0; }

echo "3. Install — copy the workbench"
mkdir -p "$DEST"
# Copy everything except live saves and the door-password token.
tar -cf - --exclude='./saves' --exclude='./bridge/.alice_token' \
  --exclude='./bridge/*.log' --exclude='./__pycache__' --exclude='./bridge/__pycache__' -C "$SRC" . | tar -xf - -C "$DEST"
chmod +x "$DEST/launch-alice.sh"
echo "Done. Start Alice:  $DEST/launch-alice.sh"
echo "Then open:          http://127.0.0.1:8081"
