#!/usr/bin/env python
"""
Clean App Launcher
Ensures app runs with proper Unicode and encoding support
"""
import os
import sys
import subprocess
from pathlib import Path

# Ensure UTF-8 encoding
os.environ['PYTHONIOENCODING'] = 'utf-8'
os.environ['PYTHONUNBUFFERED'] = '1'

# Run with minimal bytecode caching
project_root = Path(__file__).parent
app_path = project_root / 'app.py'

# Force proper stdout/stderr encoding
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

print("[INFO] Starting NixSafety Desktop App...")
print("[INFO] Setting UTF-8 encoding...")

try:
    # Execute app.py in place
    exec(open(str(app_path)).read(), {'__name__': '__main__', '__file__': str(app_path)})
except Exception as e:
    print(f"[ERROR] Failed to start app: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
