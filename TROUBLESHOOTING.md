 TROUBLESHOOTING & FAQ
=======================

Community Emergency Alert System - Common Issues & Solutions

TABLE OF CONTENTS
=================
1. Installation Issues
2. Database Problems
3. UI/Display Issues
4. Authentication Issues
5. Notification Problems
6. Performance Issues
7. Common Error Messages
8. FAQ

1. INSTALLATION ISSUES
======================

Problem: Python not found

Symptoms:
     "python: command not found"
     "'python' is not recognized as an internal or external command"

Solutions:
    Windows:
    1. Visit python.org
    2. Download Python 3.9+
    3. IMPORTANT: Check "Add Python to PATH"
    4. Reinstall if needed
    5. Verify: python --version
    
    Linux:
    1. sudo apt-get install python3
    2. sudo apt-get install python3-pip
    3. Verify: python3 --version
    
    macOS:
    1. brew install python3
    2. Verify: python3 --version

Problem: tkinter not found

Symptoms:
     "ModuleNotFoundError: No module named 'tkinter'"
     GUI window doesn't open

Solutions:
    Windows:
    1. Uninstall Python
    2. Reinstall with "tcl/tk and IDLE" checked
    3. Verify: python -m tkinter
    
    Linux (Ubuntu/Debian):
    1. sudo apt-get install python3-tk
    2. Verify: python3 -m tkinter
    
    Linux (Fedora):
    1. sudo dnf install python3-tkinter
    
    macOS:
    1. brew install python-tk
    2. Or use python.org installer

Problem: Dependencies not installed

Solution:
    pip install -r requirements.txt
    
    Or specifically:
    python -m pip install --upgrade pip
    python -m pip install tkinter


Symptoms:
     Phone app cannot connect to channel 7

Solutions:
    Windows:
    2. Pair the phone with the PC first.
    3. Install dependencies: pip install -r requirements.txt

    Linux:
    2. Pair and trust the phone device.
    4. Install dependencies: pip install -r requirements.txt

    General:
    1. Restart the app after pairing a new phone.
    3. Keep receiver app connected in foreground/background service mode.

2. DATABASE PROBLEMS
====================

Problem: "Database is locked"

Cause:
     Multiple instances accessing database
     Connection not closed properly
     File permissions issue

Solutions:
    1. Close all app instances
    2. Wait 5-10 seconds
    3. Delete emergency_alerts.db.lock if exists
    4. Try again
    
    If persists:
    1. Delete emergency_alerts.db
    2. Run: python demo_data.py
    3. Fresh database recreated

Problem: "No such table: alerts"

Cause:
     Database corrupted
     Tables not created
     Wrong database file

Solutions:
    1. Delete emergency_alerts.db
    2. Run: python demo_data.py
    3. Reopens fresh database
    
    Or:
    1. Delete emergency_alerts.db
    2. Run: python app.py
    3. Tables auto-created on first run

Problem: "UNIQUE constraint failed: users.email"

Cause:
     Email already registered in system
     Trying to register same email twice

Solutions:
    1. Use different email address
    2. OR delete database and restart
    3. OR try login with existing email and password

Problem: Database file is corrupted

Symptoms:
     Random SQL errors
     "database disk image is malformed"
     Frequent crashes

Solutions:
    1. Backup current database (copy emergency_alerts.db)
    2. Delete emergency_alerts.db
    3. Run: python demo_data.py
    4. Data lost but system restored
    
    Prevention:
     Don't force close app
     Avoid deleting database while app running
     Backup regularly

Problem: alerts.log file not created

Cause:
     No write permission in directory
     Disk full
     Path doesn't exist

Solutions:
    1. Check directory permissions
    2. Verify disk space: df -h
    3. Try moving project to different folder
    4. Create alerts.log manually: touch alerts.log

3. UI/DISPLAY ISSUES
====================

Problem: Window doesn't open

Symptoms:
     Script runs but no window appears
     Process running but invisible

Solutions:
    1. Check taskbar for hidden window
    2. Try running with: python -u app.py
    3. Check for error messages in terminal
    4. Try: python -m pdb app.py
    5. Verify display available (not headless)

Problem: Buttons/text not visible

Cause:
     Text color same as background
     Font not installed
     Window too small

Solutions:
    1. Resize window larger
    2. Check theme colors
    3. Reset window: restart app
    4. Update tkinter: pip install --upgrade tkinter

Problem: Scrollbars not working

Symptoms:
     Can't scroll through alert list
     Scrollbar appears but doesn't work

Solutions:
    1. Try clicking scrollbar track
    2. Use keyboard arrows to scroll
    3. Resize window to see all content
    4. Restart application

Problem: Form fields not accepting input

Symptoms:
     Can't type in text fields
     Buttons don't respond

Solutions:
    1. Click inside text field first (focus)
    2. Check if entry widget disabled
    3. Restart application
    4. Try different keyboard layout

Problem: Dashboard charts not displaying

Cause:
     No data in database
     Rendering error

Solutions:
    1. Run: python demo_data.py
    2. Login to app
    3. Navigate to Dashboard
    4. Charts should appear with data

Problem: Window freezes during operations

Cause:
     Long-running database query
     No threading for background tasks

Solutions:
    1. Wait 5-10 seconds (query completing)
    2. Click another tab temporarily
    3. Restart if frozen > 30 seconds
    4. Check database size (too large)

4. AUTHENTICATION ISSUES
=======================

Problem: Can't login

Symptoms:
     "Invalid credentials" message
     Can't access any demo account

Solutions:
    1. Verify exact email and password
    2. Check for typos (case-sensitive password)
    3. Reset database: delete emergency_alerts.db
    4. Run: python demo_data.py
    5. Use credentials from output
    
    Default demo credentials:
    Email: john.smith@email.com
    Password: password123

Problem: Forgot password

Cause:
     No password recovery implemented
     SHA256 hash one-way encryption

Solutions:
    1. Delete emergency_alerts.db
    2. Run: python demo_data.py
    3. Use new demo credentials
    
    For custom users:
    1. Can only reset if you own the system
    2. Delete database and recreate
    3. OR manually set password_hash in database

Problem: Registration fails

Symptoms:
     "Email already registered"
     "Invalid [field]"

Solutions:
    Check validation rules:
     Name: min 2 characters
     Email: valid format (user@domain.com)
     Phone: 10-15 digits
     Location: min 2 characters
     Password: min 6 characters
    
    Fix and try again with valid data

Problem: "Email already registered"

Cause:
     Email is unique constraint
     Can't use same email twice

Solutions:
    1. Use different email
    2. Or delete database and restart
    3. Contact system admin for data access

5. NOTIFICATION PROBLEMS
=======================

Problem: No notifications appearing

Cause:
     No users in database
     Notifications sent but not read
     Polling disabled

Solutions:
    1. Run: python demo_data.py (creates users)
    2. Login
    3. Go to "Report Incident" tab
    4. Submit new incident
    5. Switch to "Notifications" tab
    6. Notifications should appear

Problem: Notifications mark not working

Symptoms:
     Can't mark notification as read
     Delete button doesn't work

Solutions:
    1. Right-click on notificationtry context menu
    2. Make sure notification selected (highlighted)
    3. Restart app if stuck
    4. Try different notification first

Problem: Unread count not updating

Cause:
     UI cache not refreshed
     Background polling disabled

Solutions:
    1. Switch tabs and switch back
    2. Click refresh button ()
    3. Restart application
    4. Check if notifications exist

Problem: "alerts.log" file missing

Symptoms:
     Notification console output works
     No alerts.log file in project folder

Solutions:
    1. Create manually: touch alerts.log
    2. Or: In app, report incident (creates file)
    3. Check file permissions in folder
    4. Verify disk space available

6. PERFORMANCE ISSUES
====================

Problem: App runs slow

Symptoms:
     Slow response to button clicks
     Freezes during operations
     High CPU usage

Solutions:
    1. Check database size: more than 10,000 alerts
    2. If large: consider archiving old data
    3. Add indexes (see CONFIGURATION.md)
    4. Close other apps to free RAM
    5. Restart application
    6. Delete old alerts.log file

Problem: Notification polling consuming CPU

Cause:
     Polling interval too short
     Heavy database queries

Solutions:
    1. Increase polling to 60s (default 30s)
    2. Disable notifications (edit app.py)
    3. Reduce database lookups
    4. See CONFIGURATION.md for tuning

Problem: Memory usage growing

Cause:
     Treeview items not cleared properly
     Notifications cached in memory
     Long-running session

Solutions:
    1. Restart application periodically
    2. Don't load thousands of alerts at once
    3. Close and reopen tabs
    4. Use time filters (last 24h, not all-time)

7. COMMON ERROR MESSAGES
=======================

Error: "No such table: users"

Cause: Database not initialized
Solution: Delete emergency_alerts.db, restart app

Error: "OperationalError: database is locked"

Cause: Multiple connections
Solution: Close all app instances, wait 10s, restart

Error: "AttributeError: 'User' object has no attribute 'id'"

Cause: User not properly initialized
Solution: Login again, restart app

Error: "TypeError: expected string or bytes-like object"

Cause: Invalid data type passed to function
Solution: Restart app, check input field values

Error: "ValueError: invalid literal for int()"

Cause: Non-numeric value in numeric field
Solution: Enter valid numbers for lat/lon

Error: "UnicodeDecodeError: 'utf-8' codec can't decode"

Cause: File encoding issue
Solution: Delete alerts.log, restart (recreates in UTF-8)

8. FREQUENTLY ASKED QUESTIONS
============================

Q: Where is my data stored?
A: In emergency_alerts.db (SQLite file) in project folder
   Can view with: sqlite3 emergency_alerts.db
   Or tools like: DB Browser for SQLite

Q: Can I backup my data?
A: Yes! Copy emergency_alerts.db to safe location
   Restore by replacing the file

Q: How do I delete a user?
A: Currently must delete from database:
   DELETE FROM users WHERE email = 'user@email.com';

Q: Can I run multiple instances?
A: No - database locks prevent this
   Open one instance only

Q: How do I export alerts?
A: See CONFIGURATION.md for export_alerts_csv() code
   Or manually: sqlite3 emergency_alerts.db ".mode csv" ".output alerts.csv" "SELECT * FROM alerts;"

Q: Can I change the database format?
A: Yes - modify DatabaseManager to use PostgreSQL
   See CONFIGURATION.md for details

Q: How do I add more incident types?
A: Edit models/alert.py, IncidentType enum
   Add new type and update UI dropdowns

Q: Can I disable notifications?
A: Yes - comment notification code in reporting_ui.py
   Or don't report incidents (notifications only on reports)

Q: How often are notifications checked?
A: Every 30 seconds
   Change in app.py line ~320

Q: Is the database encrypted?
A: No - SQLite doesn't encrypt by default
   See CONFIGURATION.md for encryption options

Q: Can users see alerts from other users?
A: Yes - all users see all active alerts
   Change in alert_service.py if desired

Q: How long do alerts stay "active"?
A: Until manually changed to "resolved"
   See alert status in View Alerts tab

Q: Can I add email alerts?
A: Yes - modify notification_service.py
   Requires email library (smtplib) integration

Q: What if I want to run this on a server?
A: Convert to REST API with Flask/FastAPI
   Share same database backend
   Use ngrok for local testing

Q: How do I format coordinates correctly?
A: Latitude: -90 to 90 (negative = South)
   Longitude: -180 to 180 (negative = West)
   Example: 40.7128 N, -74.0060 W

GETTING HELP
============

1. Check this troubleshooting guide first
2. Read README.md for general info
3. Read TECHNICAL.md for architecture
4. Check CONFIGURATION.md for settings
5. Review source code comments
6. Check database integrity: SELECT COUNT(*) FROM users;

If all else fails:
1. Delete emergency_alerts.db
2. Run: python demo_data.py
3. Restart application
4. System reset to clean state

REPORTING ISSUES
================

When reporting issues, include:
1. Error message (exact text)
2. Steps to reproduce
3. Python version: python --version
4. tkinter version: python -m tkinter
5. OS: Windows/Linux/macOS
6. Actions before error occurred
7. Any modifications made to code

RECOVERY STEPS
==============

If system becomes unstable:

1. Force close app (Ctrl+C in terminal)
2. Delete emergency_alerts.db
3. Delete alerts.log
4. Run: python demo_data.py
5. Run: python app.py
6. System restored to working state

Note: This deletes all custom data - keep backups!

This troubleshooting guide covers most common issues.
For advanced problems, refer to system logs and code comments.

Version: 1.0.0
Last Updated: 2025

