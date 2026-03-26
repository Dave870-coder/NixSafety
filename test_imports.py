import sys
import importlib.util

success_count = 0
failure_count = 0
modules = [
    'database',
    'app',
    'services.alert_service',
    'services.notification_service',
    'services.user_service',
    'services.alarm_engine',
    'ui.dashboard_ui',
    'ui.alerts_viewer_ui',
]

print("Testing module availability:")
print("=" * 60)
for mod_name in modules:
    try:
        __import__(mod_name)
        print(f"✓ {mod_name}")
        success_count += 1
    except Exception as e:
        print(f"✗ {mod_name}: {str(e)[:50]}")
        failure_count += 1

print("=" * 60)
print(f"Results: {success_count} OK, {failure_count} FAILED")

if failure_count == 0:
    print("\n✓ All modules load successfully - app is ready to start!")
else:
    print(f"\n✗ {failure_count} module(s) failed to load - check dependencies")
    sys.exit(1)
