#!/usr/bin/env python3
"""
Database Foreign Key Constraint Diagnostic
"""
import sqlite3
from pathlib import Path
from database import DatabaseManager

print("\n" + "="*70)
print("DATABASE FOREIGN KEY CONSTRAINT DIAGNOSTIC")
print("="*70 + "\n")

db = DatabaseManager()

# Check foreign keys status
try:
    result = db.fetch_one("PRAGMA foreign_keys")
    print(f"Foreign Keys Enabled: {result[0] if result else 'Unknown'}\n")
except Exception as e:
    print(f"Error checking FK status: {e}\n")

# List all tables
try:
    tables = db.fetch_all("SELECT name FROM sqlite_master WHERE type='table'")
    table_names = [t[0] for t in tables]
    print(f"Database Tables ({len(table_names)}):")
    for tbl in sorted(table_names):
        print(f"  - {tbl}")
except Exception as e:
    print(f"Error listing tables: {e}")

print("\n" + "="*70)
print("FOREIGN KEY CONSTRAINTS")
print("="*70 + "\n")

# Check each table for foreign keys
try:
    for table_name in sorted(table_names):
        fks = db.fetch_all(f"PRAGMA foreign_key_list({table_name})")
        if fks:
            print(f"\n{table_name.upper()}: {len(fks)} foreign keys")
            for fk in fks:
                print(f"  - Column {fk[3]} → {fk[2]}({fk[4]})")
        else:
            print(f"\n{table_name.upper()}: No foreign keys")
except Exception as e:
    print(f"Error checking foreign keys: {e}")

print("\n" + "="*70)
print("DATA INTEGRITY CHECK")
print("="*70 + "\n")

# Check for orphaned records
try:
    # Check notifications with non-existent alerts
    orphaned_notifs = db.fetch_all("""
        SELECT COUNT(*) FROM notifications n
        WHERE NOT EXISTS (SELECT 1 FROM alerts a WHERE a.id = n.alert_id)
    """)
    print(f"Orphaned notifications: {orphaned_notifs[0][0] if orphaned_notifs else 0}")
    
    # Check notifications with non-existent users
    orphaned_users = db.fetch_all("""
        SELECT COUNT(*) FROM notifications n
        WHERE NOT EXISTS (SELECT 1 FROM users u WHERE u.id = n.user_id)
    """)
    print(f"Notifications with invalid users: {orphaned_users[0][0] if orphaned_users else 0}")
    
    # Check alerts with non-existent users
    orphaned_alerts = db.fetch_all("""
        SELECT COUNT(*) FROM alerts a
        WHERE NOT EXISTS (SELECT 1 FROM users u WHERE u.id = a.user_id)
    """)
    print(f"Alerts with invalid users: {orphaned_alerts[0][0] if orphaned_alerts else 0}")
    
except Exception as e:
    print(f"Error checking data integrity: {e}")

print("\n" + "="*70 + "\n")

db.close()
