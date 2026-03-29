#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

echo "[NixSafety] Building macOS installer..."

if [[ "$OSTYPE" != darwin* ]]; then
  echo "[NixSafety] This script must be run on macOS."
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

echo "[NixSafety] Running PyInstaller for macOS app bundle..."
"$PY_EXE" -m PyInstaller \
  --noconfirm \
  --clean \
  --windowed \
  --onedir \
  --name NixSafetyDesktop \
  Start_NixSafety.pyw

APP_PATH="dist/NixSafetyDesktop.app"
if [[ ! -d "$APP_PATH" ]]; then
  echo "[NixSafety] Build finished but $APP_PATH was not found."
  exit 1
fi

if ! command -v pkgbuild >/dev/null 2>&1; then
  echo "[NixSafety] pkgbuild not found. Xcode command line tools are required."
  echo "[NixSafety] Run: xcode-select --install"
  exit 1
fi

PKG_ROOT="build/macos/pkgroot"
rm -rf "$PKG_ROOT"
mkdir -p "$PKG_ROOT/Applications"
cp -R "$APP_PATH" "$PKG_ROOT/Applications/"

PKG_OUT="dist/NixSafetyDesktop-macOS.pkg"
rm -f "$PKG_OUT"

pkgbuild \
  --root "$PKG_ROOT" \
  --identifier "com.nixsafety.desktop" \
  --version "1.0.0" \
  --install-location "/" \
  "$PKG_OUT"

echo "[NixSafety] macOS installer created:"
echo "  $ROOT_DIR/$PKG_OUT"
