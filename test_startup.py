#!/usr/bin/env python3
"""
Test app startup to identify runtime errors
"""
import sys
import os
from io import StringIO

# Redirect stderr to capture errors
class ErrorCapture:
    def __init__(self):
        self.errors = []
        self.original_stderr = sys.stderr
    
    def __enter__(self):
        sys.stderr = self
        return self
    
    def __exit__(self, *args):
        sys.stderr = self.original_stderr
    
    def write(self, msg):
        self.errors.append(msg)
        self.original_stderr.write(msg)
    
    def flush(self):
        pass

print("=" * 70)
print("TESTING APPLICATION STARTUP FOR FK ERRORS")
print("=" * 70 + "\n")

try:
    # Try importing all modules
    print("Testing module imports...")
    from database import DatabaseManager
    from services.alert_service import AlertService
    from services.notification_service import NotificationService
    from services.user_service import UserService
    from services.alarm_engine import AlarmEngine
    print("✓ All modules imported successfully\n")
    
    # Initialize database and services
    print("Initializing database and services...")
    db = DatabaseManager()
    
    alert_service = AlertService(db)
    user_service = UserService(db)
    notification_service = NotificationService(db)
    alarm_engine = AlarmEngine(db)
    
    print("✓ Database and services initialized\n")
    
    # Test creating an alert
    print("Testing alert creation...")
    # First verify we have a user
    users = db.fetch_all("SELECT id, name FROM users LIMIT 1")
    if not users:
        print("✗ No users in database - creating test user...")
        user_id = user_service.register_user("Test User", "test@test.com", "0801234567", "Test Location", "password123", "citizen")
        if not user_id:
            print("✗ Failed to create test user")
        else:
            print(f"✓ Created test user ID: {user_id}")
    else:
        user_id = users[0][0]
        print(f"✓ Found user ID: {user_id}")
    
    # Try creating an alert
    success, msg, alert_id = alert_service.report_incident(
        user_id=user_id,
        incident_type="FK Test Incident " + str(int(__import__('time').time())),
        description="This is a test incident for FK verification",
        location="Test Location " + str(int(__import__('time').time())),
        severity="low",
        street_address="123 Test St",
        zip_code="12345",
        latitude=0.0,
        longitude=0.0,
        photo_path=None,
        identity_documents=[]
    )
    
    if success and alert_id:
        print(f"✓ Alert created successfully: ID {alert_id}")
        
        # Test creating a notification
        print("\nTesting notification creation...")
        success, msg, notif_id = notification_service.create_notification(
            alert_id=alert_id,
            user_id=user_id,
            message="Test notification"
        )
        
        if success:
            print(f"✓ Notification created successfully: ID {notif_id}")
        else:
            print(f"✗ Notification creation failed: {msg}")
    else:
        print(f"✗ Alert creation failed: {msg}")
    
    db.close()
    print("\n✓ All tests completed")
    
except Exception as e:
    print(f"✗ Error during testing: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70 + "\n")
