#!/usr/bin/env python3
"""
Test Foreign Key Constraint Violations
"""
from database import DatabaseManager

print("=" * 70)
print("TESTING FOREIGN KEY CONSTRAINT HANDLING")
print("=" * 70 + "\n")

db = DatabaseManager()

print("Test 1: Creating notification with invalid alert_id...")
try:
    result = db.execute_insert(
        "INSERT INTO notifications (alert_id, user_id, message) VALUES (?, ?, ?)",
        (99999, 1, "Test message with invalid alert")
    )
    if result:
        print(f"✗ FAIL: FK violation not caught! Created notification ID: {result}")
    else:
        print(f"✓ PASS: FK violation properly prevented (execute_insert returned None)")
except Exception as e:
    print(f"✗ FAIL: Exception thrown: {e}")

print("\nTest 2: Creating notification with invalid user_id...")
try:
    # First get a valid alert ID
    alert = db.fetch_one("SELECT id FROM alerts LIMIT 1")
    alert_id = alert[0] if alert else 1
    
    result = db.execute_insert(
        "INSERT INTO notifications (alert_id, user_id, message) VALUES (?, ?, ?)",
        (alert_id, 99999, "Test message with invalid user")
    )
    if result:
        print(f"✗ FAIL: FK violation not caught! Created notification ID: {result}")
    else:
        print(f"✓ PASS: FK violation properly prevented (execute_insert returned None)")
except Exception as e:
    print(f"✗ FAIL: Exception thrown: {e}")

print("\nTest 3: Creating alert with invalid user_id...")
try:
    result = db.execute_insert(
        "INSERT INTO alerts (user_id, incident_type, description, location, severity, status, verification_status) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (99999, "Test", "Test description", "Test location", "low", "pending", "pending")
    )
    if result:
        print(f"✗ FAIL: FK violation not caught! Created alert ID: {result}")
    else:
        print(f"✓ PASS: FK violation properly prevented (execute_insert returned None)")
except Exception as e:
    print(f"✗ FAIL: Exception thrown: {e}")

print("\nTest 4: Checking execute_query with FK violation...")
try:
    result = db.execute_query(
        "INSERT INTO notifications (alert_id, user_id, message) VALUES (?, ?, ?)",
        (99999, 1, "Test message with invalid alert")
    )
    if result:
        print(f"✗ FAIL: FK violation not caught! execute_query returned True")
    else:
        print(f"✓ PASS: FK violation properly handled (execute_query returned False)")
except Exception as e:
    print(f"✗ FAIL: Exception thrown: {e}")

db.close()

print("\n" + "=" * 70 + "\n")
