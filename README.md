# NixSafety

NixSafety is a desktop emergency coordination application built with Python and Tkinter.
It supports three operational roles:
- citizen: submit incident reports
- community_security: verify incidents and trigger local alarms
- government_security: monitor escalations, response readiness, and reports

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
python test_imports.py
python test_comprehensive.py
python test_startup.py
python test_app_startup.py
python comprehensive_verification.py
```
