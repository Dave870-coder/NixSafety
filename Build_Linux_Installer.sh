#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

echo "[NixSafety] Building Linux package..."

if [[ "$OSTYPE" == darwin* ]]; then
  echo "[NixSafety] This script is for Linux. Use Build_Mac_Installer.sh on macOS."
  exit 1
fi

if [[ "$(uname -s)" != "Linux" ]]; then
  echo "[NixSafety] This script must be run on Linux."
  exit 1
fi

PY_EXE=".venv/bin/python3"
if [[ ! -x "$PY_EXE" ]]; then
  PY_EXE=".venv/bin/python"
fi

if [[ ! -x "$PY_EXE" ]]; then
  echo "[NixSafety] Python virtual environment not found at .venv."
  echo "[NixSafety] Create one with: python3 -m venv .venv"
  exit 1
fi

"$PY_EXE" -m pip install --disable-pip-version-check --quiet pyinstaller

echo "[NixSafety] Running PyInstaller for Linux binary..."
"$PY_EXE" -m PyInstaller \
  --noconfirm \
  --clean \
  --noconsole \
  --onefile \
  --name nixsafety-desktop \
  Start_NixSafety.pyw

BIN_PATH="dist/nixsafety-desktop"
if [[ ! -f "$BIN_PATH" ]]; then
  echo "[NixSafety] Build finished but $BIN_PATH was not found."
  exit 1
fi

STAGE_DIR="build/linux-installer"
rm -rf "$STAGE_DIR"
mkdir -p "$STAGE_DIR"

cp "$BIN_PATH" "$STAGE_DIR/nixsafety-desktop"
cp "installer/linux/install.sh" "$STAGE_DIR/install.sh"
cp "installer/linux/uninstall.sh" "$STAGE_DIR/uninstall.sh"
cp "installer/linux/nixsafety.desktop" "$STAGE_DIR/nixsafety.desktop"

chmod +x "$STAGE_DIR/nixsafety-desktop" "$STAGE_DIR/install.sh" "$STAGE_DIR/uninstall.sh"

TARBALL="dist/NixSafetyDesktop-linux.tar.gz"
rm -f "$TARBALL"

tar -C "$STAGE_DIR" -czf "$ROOT_DIR/$TARBALL" .

echo "[NixSafety] Linux package created:"
echo "  $ROOT_DIR/$TARBALL"
echo "[NixSafety] Extract and run ./install.sh to install system-wide."
