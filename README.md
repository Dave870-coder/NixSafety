# NixSafety

NixSafety is a desktop emergency coordination application built with Python and Tkinter.
It supports three operational roles:
- citizen: submit incident reports
- community_security: verify incidents and trigger local alarms
- government_security: monitor escalations, response readiness, and reports

## Current Verified Status (2026-03-29)
- All startup, import, and comprehensive verification scripts pass in `.venv`.
- Phone QR broadcast page is active with large emergency bell UI, ringtone loop (user-enabled), and vibration loop on supported devices.
- Government escalation, report export, and dashboard workflows are operational.

## Current Technology Stack
- Language: Python 3.9+
- Desktop UI: Tkinter + ttk
- Local database: SQLite (foreign keys enabled)
- Background scheduling: APScheduler
- Notifications/integrations: requests, Twilio SDK (optional)
- Reporting: reportlab
- Imaging: Pillow
- Drag and drop uploads: tkinterdnd2
- Voice alerts: pyttsx3
- Testing: pytest and built-in smoke scripts

## Core Architecture
- app.py: application startup, role shell, and orchestration
- database.py: schema setup and low-level SQL helpers
- services/: business logic (alerts, users, notifications, alarms, analytics)
- ui/: desktop views for reporting, dashboard, alerts, notifications, and auth
- models/: core domain models

## Run
```powershell
python -m pip install -r requirements.txt
python launch.py
```

Alternative direct entrypoint:
```powershell
python app.py
```

## Recommended Windows launch
```powershell
Start_NixSafety_Desktop.bat
```

## Build Distributables

### Windows
Build executable:
```powershell
Build_Exe.bat
```

Build installer (requires Inno Setup 6):
```powershell
Build_Installer.bat
```

### macOS
Build macOS app installer package (run on macOS):
```bash
chmod +x Build_Mac_Installer.sh
./Build_Mac_Installer.sh
```

Output:
- `dist/NixSafetyDesktop-macOS.pkg`

### Linux
Build Linux distributable tarball (run on Linux):
```bash
chmod +x Build_Linux_Installer.sh
./Build_Linux_Installer.sh
```

Output:
- `dist/NixSafetyDesktop-linux.tar.gz`

Install on Linux target machine:
```bash
tar -xzf NixSafetyDesktop-linux.tar.gz
sudo ./install.sh
```

## IDE and Hackathon Portability
- Open the project root as the working directory.
- Use the `.venv` interpreter in your IDE.
- Run `launch.py` for the most reliable startup path.
- Validate before demo with `python comprehensive_verification.py`.

## Production Readiness
- Legacy external device transport removed from runtime and dashboard
- Startup flow hardened for IDE and terminal execution
- Import and compile checks clean
- Comprehensive test suite passing

## Validation Commands
```powershell
c:/Users/Dave/Documents/NixSafety/.venv/Scripts/python.exe test_imports.py
c:/Users/Dave/Documents/NixSafety/.venv/Scripts/python.exe test_comprehensive.py
c:/Users/Dave/Documents/NixSafety/.venv/Scripts/python.exe test_startup.py
c:/Users/Dave/Documents/NixSafety/.venv/Scripts/python.exe test_app_startup.py
c:/Users/Dave/Documents/NixSafety/.venv/Scripts/python.exe comprehensive_verification.py
```
