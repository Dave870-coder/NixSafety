# Start Here

## Fast Start
Windows:
```batch
Start_NixSafety_Desktop.bat
```

Any platform:
```powershell
python -m pip install -r requirements.txt
python launch.py
```

## What You Get
- Role-based desktop UI for citizen, community security, and government security
- Incident reporting and verification workflow
- Global local alarm controls (desktop siren + voice)
- Analytics, queue management, and report export

## Verification
```powershell
python test_imports.py
python test_comprehensive.py
python test_startup.py
python test_app_startup.py
python comprehensive_verification.py
```

Expected result: all tests pass and app starts without import errors.

## Key Docs
- README.md
- QUICKSTART.md
- TECHNICAL.md
- PRODUCTION_SUMMARY.md
- FINAL_VERIFICATION.md
