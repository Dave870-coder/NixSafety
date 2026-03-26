#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NixSafety Comprehensive Test Suite
Validates all functionality before production deployment
"""

import sys
import os
import sqlite3
from pathlib import Path
from datetime import datetime

def _configure_console_encoding():
    """Configure UTF-8 console output only for direct script execution."""
    if os.name == 'nt' and hasattr(sys.stdout, 'buffer'):
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='ignore')

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


class RunResults:
    def __init__(self):
        self.passed = []
        self.failed = []
        self.warnings = []

    def add_pass(self, test_name, message=""):
        self.passed.append((test_name, message))
        print(f"✓ {test_name}" + (f" ({message})" if message else ""))

    def add_fail(self, test_name, error):
        self.failed.append((test_name, str(error)))
        print(f"✗ {test_name}: {error}")

    def add_warning(self, test_name, message):
        self.warnings.append((test_name, message))
        print(f"⚠ {test_name}: {message}")

    def summary(self):
        total = len(self.passed) + len(self.failed)
        print("\n" + "=" * 70)
        print(f"TEST SUMMARY: {len(self.passed)}/{total} passed")
        if self.failed:
            print(f"\n{len(self.failed)} FAILURES:")
            for test, error in self.failed:
                print(f"  • {test}: {error[:60]}")
        if self.warnings:
            print(f"\n{len(self.warnings)} WARNINGS:")
            for test, msg in self.warnings:
                print(f"  • {test}: {msg[:60]}")
        print("=" * 70)
        return len(self.failed) == 0


def check_python_version(results):
    """Test Python version compatibility."""
    if sys.version_info >= (3, 9):
        results.add_pass("Python Version", f"3.{sys.version_info.minor}")
    else:
        results.add_fail("Python Version", f"3.9+ required, got 3.{sys.version_info.minor}")


def check_module_imports(results):
    """Test all critical module imports."""
    modules = [
        ('database', 'Database'),
        ('app', 'Main App'),
        ('models.alert', 'Alert Model'),
        ('models.user', 'User Model'),
        ('services.alert_service', 'Alert Service'),
        ('services.notification_service', 'Notification Service'),
        ('services.user_service', 'User Service'),
        ('services.alarm_engine', 'Alarm Engine'),
        ('ui.dashboard_ui', 'Dashboard UI'),
        ('ui.alerts_viewer_ui', 'Alerts Viewer UI'),
    ]
    
    for module_name, display_name in modules:
        try:
            __import__(module_name)
            results.add_pass(f"Import {display_name}", module_name)
        except ImportError as e:
            results.add_fail(f"Import {display_name}", str(e)[:50])


def check_database(results):
    """Test database connectivity and operations."""
    try:
        from database import DatabaseManager
        
        db = DatabaseManager()
        
        # Test connection
        try:
            test_result = db.fetch_one("SELECT 1")
            if test_result:
                results.add_pass("Database Connection", "SQLite connected")
            else:
                results.add_fail("Database Connection", "No response")
        except Exception as e:
            results.add_fail("Database Connection", str(e)[:50])
            return
        
        # Test users table
        try:
            users = db.fetch_all("SELECT COUNT(*) FROM users")
            user_count = users[0][0] if users else 0
            results.add_pass("Database Users Table", f"{user_count} users")
        except Exception as e:
            results.add_fail("Database Users Table", str(e)[:50])
        
        # Test alerts table
        try:
            alerts = db.fetch_all("SELECT COUNT(*) FROM alerts")
            alert_count = alerts[0][0] if alerts else 0
            results.add_pass("Database Alerts Table", f"{alert_count} alerts")
        except Exception as e:
            results.add_fail("Database Alerts Table", str(e)[:50])
        
        # Test notifications table
        try:
            notifs = db.fetch_all("SELECT COUNT(*) FROM notifications")
            notif_count = notifs[0][0] if notifs else 0
            results.add_pass("Database Notifications Table", f"{notif_count} notifications")
        except Exception as e:
            results.add_fail("Database Notifications Table", str(e)[:50])
            
    except Exception as e:
        results.add_fail("Database Module", str(e)[:50])


def check_services(results):
    """Test service instantiation."""
    try:
        from database import DatabaseManager
        from services import (
            AlertService,
            NotificationService,
            UserService,
            AlarmEngine,
        )
        
        db = DatabaseManager()
        
        try:
            AlertService(db)
            results.add_pass("Service AlertService", "instantiated")
        except Exception as e:
            results.add_fail("Service AlertService", str(e)[:50])
        
        try:
            NotificationService(db)
            results.add_pass("Service NotificationService", "instantiated")
        except Exception as e:
            results.add_fail("Service NotificationService", str(e)[:50])
        
        try:
            UserService(db)
            results.add_pass("Service UserService", "instantiated")
        except Exception as e:
            results.add_fail("Service UserService", str(e)[:50])
        
        try:
            AlarmEngine(db)
            results.add_pass("Service AlarmEngine", "instantiated")
        except Exception as e:
            results.add_fail("Service AlarmEngine", str(e)[:50])
            
    except Exception as e:
        results.add_fail("Services Loading", str(e)[:50])


def check_ui_components(results):
    """Test UI component imports (without instantiation)."""
    try:
        from ui import IncidentReportingUI, AlertsViewerUI, DashboardUI, NotificationsUI
        results.add_pass("UI Components", "All imports successful")
    except ImportError as e:
        results.add_fail("UI Components", str(e)[:50])


def check_optional_dependencies(results):
    """Check optional dependencies."""
    optional = {
        'tkinterdnd2': 'Drag-and-drop support',
        'PIL': 'Image processing',
        'requests': 'HTTP requests',
    }
    
    for pkg_name, pkg_desc in optional.items():
        try:
            import_name = 'PIL' if pkg_name == 'PIL' else pkg_name
            __import__(import_name)
            results.add_pass(f"Optional {pkg_name}", f"available ({pkg_desc})")
        except ImportError:
            results.add_warning(f"Optional {pkg_name}", f"not installed ({pkg_desc})")


def check_display_settings(results):
    """Test display detection capability."""
    try:
        import tkinter as tk
        
        root = tk.Tk()
        root.withdraw()
        
        screen_width = root.winfo_screenwidth()
        screen_height = root.winfo_screenheight()
        
        root.destroy()
        
        results.add_pass("Display Detection", f"{screen_width}x{screen_height}")
        
        # Validate responsive sizing logic
        if screen_width >= 3840:
            size_category = "4K/Projector"
        elif screen_width >= 2560:
            size_category = "High-res"
        elif screen_width >= 1920:
            size_category = "Full HD"
        else:
            size_category = "Laptop/Small"
            
        results.add_pass("Display Category", size_category)
        
    except Exception as e:
        results.add_fail("Display Detection", str(e)[:50])


def check_file_structure(results):
    """Test project file structure."""
    required_files = {
        'app.py': 'Main app',
        'database.py': 'Database',
        'requirements.txt': 'Dependencies',
        'models/__init__.py': 'Models module',
        'services/__init__.py': 'Services module',
        'ui/__init__.py': 'UI module',
    }
    
    for file_path, description in required_files.items():
        full_path = PROJECT_ROOT / file_path
        if full_path.exists():
            size = full_path.stat().st_size
            results.add_pass(f"File {description}", f"{file_path} ({size} bytes)")
        else:
            results.add_fail(f"File {description}", f"{file_path} not found")


def main():
    """Run all tests."""
    print("\n" + "=" * 70)
    print("🚨 NixSafety Comprehensive Test Suite")
    print("=" * 70 + "\n")
    
    results = RunResults()
    
    # Run test categories
    print("Testing Python Environment...")
    check_python_version(results)
    print()
    
    print("Testing Module Imports...")
    check_module_imports(results)
    print()
    
    print("Testing File Structure...")
    check_file_structure(results)
    print()
    
    print("Testing Database...")
    check_database(results)
    print()
    
    print("Testing Services...")
    check_services(results)
    print()
    
    print("Testing UI Components...")
    check_ui_components(results)
    print()
    
    print("Testing Optional Dependencies...")
    check_optional_dependencies(results)
    print()
    
    print("Testing Display Settings...")
    check_display_settings(results)
    print()
    
    # Print summary
    all_pass = results.summary()
    
    if all_pass:
        print("\n✓ All critical tests passed - app is ready for production!")
        return 0
    else:
        print("\n✗ Some tests failed - review the errors above")
        return 1


if __name__ == '__main__':
    _configure_console_encoding()
    sys.exit(main())
