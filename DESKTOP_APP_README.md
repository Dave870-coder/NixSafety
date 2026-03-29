# NixSafety Desktop App - Setup, Usage, and Hackathon Run Guide

## Current Verified Status (2026-03-29)

- Desktop startup and all core validation scripts pass in `.venv`.
- Global alarm controls synchronize with phone QR broadcast state.
- Phone broadcast page provides a large red bell emergency UI with continuous ring and vibration behavior while active.

## 1. Prerequisites

- Windows 10/11, macOS 12+, or Linux
- Python 3.10+
- Internet access for first dependency install

Notes:
- `tkinter` is required and is bundled with standard Python on Windows.
- This desktop app does not require Bluetooth, WebSocket, or raw socket setup.

## 2. One-Time Setup

Windows PowerShell:

```powershell
cd C:\Users\Dave\Documents\NixSafety
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

macOS/Linux:

```bash
cd /path/to/NixSafety
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

## 3. Start Options

Recommended on Windows:

```batch
Start_NixSafety_Desktop.bat
```

Direct start in any IDE terminal:

```powershell
python launch.py
```

Direct app entrypoint:

```powershell
python app.py
```

## 4. Cross-IDE Run Instructions (Hackathon Friendly)

Use this same flow in VS Code, PyCharm, IntelliJ Python plugin, or terminal:

1. Open project root folder.
2. Select interpreter from `.venv`.
3. Run `launch.py` (recommended) or `app.py`.
4. Verify with `comprehensive_verification.py` before demo.

Recommended run configuration:

- Script: `launch.py`
- Working directory: project root
- Interpreter: `.venv` Python

## 5. Dashboard Features by Role

- citizen:
	- Report incident
	- Track report updates
	- Receive notifications
- community_security:
	- Verify or reject alerts
	- Broadcast local and external alarm triggers
	- Escalate verified alerts to government security
- government_security:
	- Review escalated incidents
	- Export response reports
	- Record deployment response details

## 6. Verify Everything Before Demo

```powershell
c:/Users/Dave/Documents/NixSafety/.venv/Scripts/python.exe test_startup.py
c:/Users/Dave/Documents/NixSafety/.venv/Scripts/python.exe test_app_startup.py
c:/Users/Dave/Documents/NixSafety/.venv/Scripts/python.exe comprehensive_verification.py
```

Optional:

```powershell
c:/Users/Dave/Documents/NixSafety/.venv/Scripts/python.exe -m pytest -q
c:/Users/Dave/Documents/NixSafety/.venv/Scripts/python.exe -m compileall .
```

## 7. Troubleshooting

- App does not launch:
	- Ensure interpreter points to `.venv`.
	- Reinstall dependencies with `python -m pip install -r requirements.txt`.
- Dependency import error:
	- Run `python test_imports.py`.
- Startup crash from double-click launch:
	- Check `startup_error.log` in project root.

## 8. Hackathon Demo Flow

1. Start app with `Start_NixSafety_Desktop.bat` or `python launch.py`.
2. Login as citizen and submit an incident.
3. Login as community security and verify alert.
4. Escalate to government security.
5. Export a report from government workflow.

This demonstrates full end-to-end operation with no Bluetooth/socket dependency.

