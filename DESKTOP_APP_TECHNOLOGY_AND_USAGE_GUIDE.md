# Desktop App Technology and Usage Guide

## Technology in Use
- Python 3.9+
- Tkinter + ttk desktop UI
- SQLite database
- APScheduler background scheduling
- requests and Twilio (optional communication integration)
- reportlab PDF generation
- Pillow imaging
- tkinterdnd2 drag-and-drop uploads
- pyttsx3 text-to-speech
- pytest testing

## Project Layout
- app.py: main shell and orchestration
- ui/: desktop screens and role-specific interactions
- services/: alert, alarm, notification, analytics, and report logic
- models/: entity models
- database.py: DB schema and helpers

## Usage
1. Install dependencies:
```powershell
python -m pip install -r requirements.txt
```
2. Start:
```powershell
python app.py
```
3. Run tests:
```powershell
python test_imports.py
python test_comprehensive.py
```

## Operational Notes
- Legacy external transport is removed from this release.
- Alarm signaling is desktop-local (siren + voice + UI status).
- Design focuses on reliability for judge laptops and IDE runs.
