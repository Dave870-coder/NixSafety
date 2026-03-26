# Quickstart

## 1. Install dependencies
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 2. Start app
```powershell
python launch.py
```

Windows one-click start:
```batch
Start_NixSafety_Desktop.bat
```

## 3. Login and test workflow
1. Login as any demo user.
2. Citizen: submit a new incident report.
3. Community security: verify pending report and trigger alarm.
4. Government security: review escalated items and generate report output.

## 4. Run validation
```powershell
python test_imports.py
python test_comprehensive.py
python test_startup.py
python test_app_startup.py
python comprehensive_verification.py
```

## 5. IDE-safe startup notes
- Open the project root folder before run/debug.
- Use the `.venv` interpreter used for dependency installation.
- If needed, run with explicit interpreter path from the project venv.
