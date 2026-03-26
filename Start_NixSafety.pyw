"""Double-click launcher for NixSafety desktop app (Windows-friendly .pyw entrypoint)."""

import os
import sys
import traceback
from pathlib import Path
from tkinter import Tk, messagebox


# Anchor process to this project folder so relative paths always resolve.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)


def _show_error_dialog(text: str):
    # Display user-friendly errors when launched via double-click without terminal.
    root = Tk()
    root.withdraw()
    messagebox.showerror("NixSafety Startup Error", text)
    root.destroy()


def main():
    # Delegate startup to app.py main for a single source of truth.
    try:
        from app import main as app_main
        app_main()
    except Exception as exc:
        details = (
            f"Failed to launch NixSafety.\n\n"
            f"Error: {exc}\n"
            f"Python: {sys.executable}\n"
            f"Project: {PROJECT_ROOT}\n\n"
            "Tip: Open terminal in this folder and run:\n"
            "python -m pip install -r requirements.txt\n"
            "python app.py"
        )
        try:
            log_path = PROJECT_ROOT / "startup_error.log"
            with open(log_path, "a", encoding="utf-8") as handle:
                handle.write("\n[Start_NixSafety.pyw crash]\n")
                handle.write(details + "\n")
                handle.write(traceback.format_exc() + "\n")
        except Exception:
            pass
        _show_error_dialog(details)


if __name__ == "__main__":
    main()
