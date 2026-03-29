#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  echo "Please run as root: sudo ./install.sh"
  exit 1
fi

INSTALL_DIR="/opt/NixSafety"
BIN_NAME="nixsafety-desktop"
DESKTOP_FILE="nixsafety.desktop"

mkdir -p "$INSTALL_DIR"
install -m 755 "$BIN_NAME" "$INSTALL_DIR/$BIN_NAME"

mkdir -p /usr/local/bin
ln -sf "$INSTALL_DIR/$BIN_NAME" /usr/local/bin/$BIN_NAME

mkdir -p /usr/share/applications
install -m 644 "$DESKTOP_FILE" /usr/share/applications/$DESKTOP_FILE

if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database /usr/share/applications || true
fi

echo "NixSafety installed."
echo "Run from terminal: $BIN_NAME"
