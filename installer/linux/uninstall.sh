#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID:-$(id -u)}" -ne 0 ]]; then
  echo "Please run as root: sudo ./uninstall.sh"
  exit 1
fi

rm -f /usr/local/bin/nixsafety-desktop
rm -f /usr/share/applications/nixsafety.desktop
rm -rf /opt/NixSafety

echo "NixSafety removed."
