 CONFIGURATION & CUSTOMIZATION GUIDE
======================================

Community Emergency Alert System - Configuration Options

TABLE OF CONTENTS
=================
1. Database Configuration
2. System Settings
3. UI Customization
4. Service Parameters
5. Notification Settings
6. Logging Configuration
7. Performance Tuning
8. Security Settings

1. DATABASE CONFIGURATION
=========================

Database File Location:
    DEFAULT: emergency_alerts.db (in project root)
    
    To change location, modify database.py:
     Line: db = DatabaseManager(db_name="custom_path/alerts.db")

Database Initialization:
     Automatic on first run
     All tables created automatically
     Can reset by deleting emergency_alerts.db

Connection Pooling:
     Single connection per app instance
     Auto-committed after each operation
     Thread-safe for background operations

2. SYSTEM SETTINGS
=================

Notification Polling Interval:
    DEFAULT: 30 seconds
    
    Location: app.py line ~320
    
    Modify:
    time.sleep(30)  # Change 30 to desired seconds

Maximum Query Results:
    DEFAULT: No limit (get_all_alerts())
    
    To limit results:
     get_all_alerts(limit=100)
     get_recent_alerts(hours=24, limit=50)

Time Zone Settings:
    The system uses system time (CURRENT_TIMESTAMP)
    SQLite defaults to UTC
    
    To adjust for local timezone:
     Use strftime() in SQL queries
     Or convert in Python with datetime.timezone

3. UI CUSTOMIZATION
===================

Window Size:
    DEFAULT: 1200x700
    
    Location: app.py line ~18
    
    Modify:
    self.root.geometry("1200x700")
    
    Also set minimum:
    self.root.minsize(900, 600)

Color Scheme (Severity):
    Location: alerts_viewer_ui.py lines ~350-354
    
    Current colors:
     'low': 'lightyellow'
     'medium': 'lightsalmon'
     'high': 'lightcoral'
     'critical': 'darkred'
    
    To customize:
    severity_colors = {
        'low': '#FFFF00',      # Custom hex color
        'medium': '#FFA500',
        'high': '#FF6347',
        'critical': '#8B0000'
    }

Font Settings:
    DEFAULT: Arial, various sizes
    
    Modify in any UI file:
     Title: ("Arial", 14, "bold")
     Label: ("Arial", 10)
     Monospace: ("Courier", 9)
    
    To change globally, update all occurrences

Tab Order:
    Location: app.py lines ~220-245
    
    Current order:
    1. Dashboard
    2. Report Incident
    3. View Alerts
    4. Notifications
    
    Rearrange by changing:
    notebook.add(frame, text="Tab Name")

4. SERVICE PARAMETERS
====================

User Validation Rules:
    Location: user_service.py lines ~45-65
    
    Customizable:
     Name length: min 2  change to MIN_NAME_LENGTH = 3
     Email validation: modify validate_email() regex
     Phone digits: 10-15  change in validate_phone()
     Password length: min 6  change to MIN_PASSWORD_LENGTH = 8

    Code example:
    MIN_PASSWORD_LENGTH = 8
    if len(password) < MIN_PASSWORD_LENGTH:
        return False, "Password must be at least 8 characters"

Alert Status Values:
    Location: models/alert.py lines ~40-50
    
    Current values:
     'active' (default)
     'resolved'
     'investigating'
     'false_alarm'
    
    Add custom status:
    class AlertStatus(Enum):
        ACTIVE = "active"
        RESOLVED = "resolved"
        ON_HOLD = "on_hold"          # New status
        INVESTIGATING = "investigating"
        FALSE_ALARM = "false_alarm"

Incident Types:
    Location: models/alert.py lines ~15-28
    
    Current types:
     Fire
     Accident
     Robbery
     Medical Emergency
     Natural Disaster
     Bomb Alert
     Riot/Violence
     Power Outage
     Water Emergency
     Other
    
    To add new type:
    HAZMAT_SPILL = "Hazmat Spill"

Severity Levels:
    Location: models/alert.py lines ~30-32
    
    Current:
     low
     medium
     high
     critical
    
    Modify or add:
    class Severity(Enum):
        LOW = "low"
        MEDIUM = "medium"
        HIGH = "high"
        EXTREME = "extreme"      # New level
        CRITICAL = "critical"

Notification Radius:
    Location: alert_service.py, get_nearby_alerts()
    
    DEFAULT: 5 km
    
    Usage:
    nearby = alert_service.get_nearby_alerts(lat, lon, radius_km=10)

5. NOTIFICATION SETTINGS
=======================

Log File Location:
    DEFAULT: alerts.log (in project root)
    
    To change:
    Location: notification_service.py line ~25
    
    Modify:
    self.log_file = "custom_path/notifications.log"

Notification Format:
    Location: notification_service.py, _log_notification()
    
    Current format:
    [2025-01-15 14:30:45] Alert 5 -> User 2:  Alert: Fire reported at Downtown
    
    To customize:
    log_entry = f"[{timestamp}] CUSTOM: {message}\n"

Console Alert Display:
    Location: notification_service.py, simulate_console_alert()
    
    Current symbols:
     low: 
     medium: 
     high: 
     critical: 
    
    To modify:
    severity_symbols = {
        'low': '',
        'medium': '',
        'high': '',
        'critical': ''
    }

Send Notifications to:
    Location: notification_service.py, send_notifications_for_alert()
    
    DEFAULT: All registered users (excluding reporter)
    
    To change behavior:
    if exclude_user_id:
        query += f" WHERE id != {alert_user_id}"
    
    To send only to location-based users:
    query += f" WHERE location = '{alert.location}'"

6. LOGGING CONFIGURATION
=======================

Log File Format:
    DEFAULT: Text file with timestamps
    
    Current format:
    [TIMESTAMP] ALERT_ID -> USER_ID: MESSAGE
    
    To add more details:
    log_entry = f"[{timestamp}] Alert{alert_id} | User{user_id} | Action: {action} | {message}\n"

Log Level Control:
    Add to database.py or create new logger.py:
    
    import logging
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

Audit Trail:
    Location: alert_logs table
    
    auto-populated by notification_service.py
    
    To audit all alert changes:
    def audit_alert_change(alert_id, action, details):
        query = """INSERT INTO alert_logs (alert_id, action, details)
                   VALUES (?, ?, ?)"""
        db.execute_query(query, (alert_id, action, details))

7. PERFORMANCE TUNING
====================

Database Indexes:
    To add indexes for faster queries:
    
    In database.py, add to create_tables():
    self.cursor.execute(
        'CREATE INDEX idx_alert_type ON alerts(incident_type)'
    )

Query Optimization:
     Use LIMIT for large result sets
     Use indexes on frequent WHERE columns
     Use datetime ranges instead of scanning all

Notification Polling:
    DEFAULT: 30 seconds
    
    To reduce load:
    time.sleep(60)      # Check every minute
    
    To increase responsiveness:
    time.sleep(15)      # Check every 15 seconds
    
    Note: More frequent requires more CPU

UI Refresh Rate:
    Currently refreshes on user action
    
    To add auto-refresh:
    root.after(5000, self._refresh_ui)  # Every 5 seconds

8. SECURITY SETTINGS
====================

Password Hashing:
    Location: models/user.py, User.hash_password()
    
    Currently: SHA256
    
    To upgrade to bcrypt:
    import bcrypt
    
    @staticmethod
    def hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

Email Validation:
    Location: user_service.py, validate_email()
    
    Current regex: RFC-basic
    
    For stricter validation:
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

Session Management:
    Currently: In-memory User object
    
    To add session timeout:
    TIMEOUT = 30 * 60  # 30 minutes
    if time.time() - user.last_activity > TIMEOUT:
        logout()

Database Encryption:
    SQLite doesn't encrypt by default
    
    Options:
    1. Use SQLite with encryption extension
    2. Encrypt file at OS level
    3. Store sensitive data encrypted

Rate Limiting:
    Add to user_service.py:
    
    def check_rate_limit(email, attempts=5, window=300):  # 5 attempts per 5 min
        # Implement logic

Admin Features:
    Add to user model:
     is_admin (already exists)
    
    Add to app.py:
    if user.is_admin:
        add_admin_tab()

9. ADVANCED CUSTOMIZATIONS
=========================

Integration Points:
     Replace DB with PostgreSQL (modify DatabaseManager)
     Add email/SMS (modify NotificationService)
     Add real maps (modify AlertsViewerUI)
     Add charts (import matplotlib)

Data Export:
    Add to services:
    
    def export_alerts_csv(path):
        import csv
        with open(path, 'w') as f:
            writer = csv.writer(f)
            for alert in get_all_alerts():
                writer.writerow([...])

Real-time Updates:
    Implement WebSocket:
     Replace polling with push notifications
     Use asyncio for async operations
     Requires additional dependencies

Mobile App Integration:
    Create REST API:
     Use Flask/FastAPI
     Expose services as endpoints
     Share database with desktop app

10. TROUBLESHOOTING CONFIGURATION ISSUES
========================================

"Database is locked":
     Only one user per database instance
     Close other app instances
     Delete .db-journal file if exists

"UI rendering issues":
     Check window size is valid
     Verify fonts are installed
     Update tkinter: pip install --upgrade tkinter

"Performance slow":
     Check database size (select count(*) from alerts)
     Add indexes for slow queries
     Increase notification polling interval
     Reduce UI refresh frequency

"Notifications not working":
     Check alerts.log exists and is writable
     Verify notification_service initialized
     Check database connection active
     Ensure users exist in database

CONFIGURATION CHECKLIST
=======================

 Database location (if custom)
 Polling interval for notifications
 UI window size and appearance
 Color scheme for severity levels
 User validation rules
 Incident types and statuses
 Logging file location
 Security settings (hashing, validation)
 Performance parameters (indexes, limits)
 Notification distribution rules

RECOMMENDED DEFAULT CONFIG:
===========================

For Development:
     Polling: 15 seconds
     Notifications: console + log
     Logging: verbose
     Security: standard (SHA256)
     UI: 1200x700

For Production:
     Polling: 60 seconds
     Notifications: database + log
     Logging: errors only
     Security: bcrypt + validation
     UI: responsive sizing

For Performance Testing:
     Notifications: disabled
     Logging: minimal
     Database: indexed
     Polling: off
     UI: headless mode

For Security Audit:
     Logging: maximum verbosity
     All operations: logged
     Encryption: enabled
     Validation: strict
     Rate limiting: enabled

This configuration guide provides flexibility while maintaining system integrity.
Always backup database before making major changes.

Version: 1.0.0
Last Updated: 2025

