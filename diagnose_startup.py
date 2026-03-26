#!/usr/bin/env python3
"""Diagnostic test for NixSafety app startup"""
import sys
import os
from pathlib import Path

# UTF-8 handling
sys.stdout.reconfigure(encoding='utf-8', errors='replace') if hasattr(sys.stdout, 'reconfigure') else None
os.environ['PYTHONIOENCODING'] = 'utf-8'

PROJECT_ROOT = Path(__file__).resolve().parent
os.chdir(PROJECT_ROOT)
sys.path.insert(0, str(PROJECT_ROOT))

print("=" * 60)
print("NixSafety App Diagnostic Test")
print("=" * 60)
print()

tests = [
    ("Database Module", lambda: __import__('database')),
    ("Models.Alert", lambda: __import__('models.alert', fromlist=['Alert'])),
    ("Services.UserService", lambda: __import__('services.user_service', fromlist=['UserService'])),
    ("Services.AlertService", lambda: __import__('services.alert_service', fromlist=['AlertService'])),
    ("Services.RealtimeMonitor", lambda: __import__('services.realtime_monitor', fromlist=['RealtimeMonitorService'])),
]

passed = 0
failed = 0

for test_name, test_func in tests:
    try:
        print(f"Testing: {test_name:30s} ...", end=" ", flush=True)
        test_func()
        print("[OK]")
        passed += 1
    except Exception as e:
        print(f"[FAILED]")
        print(f"  Error: {type(e).__name__}: {str(e)[:80]}")
        failed += 1

print()
print("=" * 60)
print(f"Results: {passed} passed, {failed} failed")
if failed == 0:
    print("[OK] All diagnostics passed - app should start successfully")
    sys.exit(0)
else:
    print(f"[ERROR] {failed} test(s) failed - see errors above")
    sys.exit(1)
