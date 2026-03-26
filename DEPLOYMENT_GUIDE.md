# Deployment & Setup Guide

## Project Structure

```
NixSafety/
 models/                          # Data models
    user.py                      # User model
    alert.py                     # Alert model
    notification.py              # Notification model

 services/                        # Business logic services
    user_service.py              # User management (11 methods)
    alert_service.py             # Alert management (15+ methods)
    notification_service.py      # Notification management (12 methods)
    auth_service.py              # JWT authentication
    notification_engine.py       # Multi-channel notifications
    analytics_service.py         # Dashboard statistics (10+ methods)
    geolocation_service.py       # Location-based queries
    communication_service.py     # Email/SMS templates
    background_tasks.py          # Real-time task scheduling

 ui/                              # Tkinter GUI components
    auth_ui.py                   # Authentication UI
    dashboard_ui.py              # Dashboard with analytics
    reporting_ui.py              # Incident reporting form
    alerts_viewer_ui.py          # Alert filtering & viewing
    notifications_ui.py          # Notification management

 tests/                           # Testing suite
    test_api.py                  # Pytest suite (authentication, alerts, analytics, etc.)
    conftest.py                  # Pytest fixtures

 database.py                      # SQLite database manager
 app.py                           # Main Tkinter desktop application
 api_app.py                       # Flask REST API server
 demo_data.py                     # Demo data generator
 workflow_test.py                 # Complete workflow test script

 requirements.txt                 # Python dependencies
 .env.example                     # Environment configuration template
 API_DOCUMENTATION.md             # REST API reference
 DEPLOYMENT_GUIDE.md              # This file

 README.md                        # Main project documentation
 QUICKSTART.md                    # Quick start guide
 TECHNICAL.md                     # Technical architecture
 CONFIGURATION.md                 # Configuration guide
 TROUBLESHOOTING.md              # Common issues & solutions
```

---

## Installation Steps

### 1. Prerequisites

- Python 3.8 or higher
- pip package manager
- SQLite3 (included with Python)
- Git (optional, for version control)

### 2. Clone/Extract Project

```bash
# Navigate to project directory
cd c:\Users\Dave\Documents\NixSafety
```

### 3. Create Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

### 4. Install Dependencies

```bash
# Upgrade pip
python -m pip install --upgrade pip

# Install requirements
pip install -r requirements.txt
```

### 5. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your configuration
# Update these values:
# - SECRET_KEY: Change to a secure random string
# - Database path (optional)
# - Email/SMS settings (optional)
```

### 6. Initialize Database

```bash
# Initialize database with tables
python -c "from database import DatabaseManager; db = DatabaseManager(); db.init_database(); print(' Database initialized')"

# (Optional) Load demo data
python demo_data.py
```

### 7. Verify Installation

```bash
# Check if all modules import correctly
python -c "from database import DatabaseManager; from services.auth_service import AuthenticationService; print(' All modules imported successfully')"
```

---

## Running the System

### Option 1: Desktop Application Only

```bash
# Start the Tkinter desktop application
python app.py
```

The application will:
- Open a login window
- Allow user registration
- Provide access to dashboard, reporting, alerts, and notifications tabs
- Run locally without API server

**Demo Credentials:**
- Email: john.smith@email.com
- Password: password123

### Option 2: REST API Only

```bash
# Start the Flask API server
python api_app.py
```

The server will:
- Start on `http://localhost:5000`
- Provide REST endpoints for all functionality
- Enable background task processing
- Wait for API clients to connect

### Option 3: Both Desktop + API (Recommended)

```bash
# Terminal 1: Start API server
python api_app.py

# Terminal 2: Start desktop application
python app.py
```

### Option 4: Complete System Test

```bash
# Terminal 1: Start API server in background
python api_app.py &

# Terminal 2: Run workflow test
python workflow_test.py

# Terminal 3 (optional): Run pytest
pytest tests/test_api.py -v
```

---

## Configuration

### Environment Variables

Create `.env` file with these settings:

```ini
# Flask Configuration
FLASK_ENV=development
DEBUG=False
SECRET_KEY=change-this-to-a-random-secret-key-in-production
PORT=5000

# Database
DATABASE_PATH=./emergency_alerts.db

# JWT Settings
JWT_EXPIRY_HOURS=24
JWT_ALGORITHM=HS256

# Email Settings (Gmail SMTP)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SENDER_EMAIL=your-email@gmail.com
SENDER_PASSWORD=your-app-specific-password

# Twilio Settings (Optional - SMS)
TWILIO_ACCOUNT_SID=your-twilio-sid
TWILIO_AUTH_TOKEN=your-twilio-token
TWILIO_PHONE_NUMBER=+1234567890

# Google Maps API (Optional - Geolocation)
GOOGLE_MAPS_API_KEY=your-google-maps-api-key

# Logging
LOG_LEVEL=INFO
LOG_FILE=alerts.log

# Background Task Settings
ALERT_CHECK_INTERVAL_MINUTES=2
NOTIFICATION_CLEANUP_DAYS=30
RATE_LIMIT_WINDOW_SECONDS=3600
RATE_LIMIT_MAX_PER_WINDOW=5
```

### Gmail SMTP Setup

1. Enable "Less secure apps" or use App Passwords:
   - Go to Google Account Security settings
   - Enable 2-factor authentication
   - Generate "App Password" for Gmail
   - Use the app password in `SENDER_PASSWORD`

2. Test email:
```python
from services.communication_service import CommunicationService
from database import DatabaseManager

db = DatabaseManager()
comm = CommunicationService(db)

success, msg = comm.send_email(
    "recipient@example.com",
    "Test User",
    "confirmation",
    {"user_name": "Test", "alert_id": "123", "status": "active"}
)
print(msg)
```

---

## Database

### Schema

The system uses SQLite with these tables:

```sql
-- Users (authentication & profiles)
CREATE TABLE users (
    id INTEGER PRIMARY KEY,
    email TEXT UNIQUE,
    password TEXT,
    full_name TEXT,
    phone TEXT,
    location TEXT,
    role TEXT DEFAULT 'user',
    created_at TIMESTAMP
);

-- Alerts (incident reports)
CREATE TABLE alerts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    incident_type TEXT,
    description TEXT,
    location TEXT,
    latitude REAL,
    longitude REAL,
    severity TEXT,
    status TEXT DEFAULT 'active',
    timestamp TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id)
);

-- Notifications (alert delivery)
CREATE TABLE notifications (
    id INTEGER PRIMARY KEY,
    user_id INTEGER,
    alert_id INTEGER,
    message TEXT,
    status TEXT DEFAULT 'unread',
    created_at TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id),
    FOREIGN KEY(alert_id) REFERENCES alerts(id)
);

-- Alert Logs (audit trail)
CREATE TABLE alert_logs (
    id INTEGER PRIMARY KEY,
    alert_id INTEGER,
    action TEXT,
    timestamp TIMESTAMP,
    FOREIGN KEY(alert_id) REFERENCES alerts(id)
);

-- Statistics (pre-computed metrics)
CREATE TABLE statistics (
    id INTEGER PRIMARY KEY,
    metric_type TEXT,
    metric_value INTEGER,
    timestamp TIMESTAMP
);
```

### Database Backup

```bash
# Backup database
cp emergency_alerts.db emergency_alerts.db.backup

# Restore from backup
cp emergency_alerts.db.backup emergency_alerts.db

# Reset database
rm emergency_alerts.db
python -c "from database import DatabaseManager; db = DatabaseManager(); db.init_database()"
```

---

## Testing

### Run All Tests

```bash
# Run pytest suite
pytest tests/test_api.py -v --tb=short

# Run with coverage report
pytest tests/test_api.py --cov=. --cov-report=html

# Open coverage report
# HTML report in htmlcov/index.html
```

### Run Specific Test Class

```bash
# Test authentication
pytest tests/test_api.py::TestAuthentication -v

# Test alerts
pytest tests/test_api.py::TestAlerts -v

# Test integration workflow
pytest tests/test_api.py::TestIntegration -v
```

### Run Workflow Test

```bash
# Start API server first
python api_app.py &

# Run workflow test
python workflow_test.py

# Expected output:
#  API Health Check
#  User Registration
#  User Authentication
#  Report Incidents
#  Filter Alerts
# ... etc
```

### Manual API Testing

```bash
# Using curl
curl -X GET http://localhost:5000/api/health

# Using Python requests
python -c "
import requests
response = requests.get('http://localhost:5000/api/health')
print(response.json())
"

# Using Postman
# Import from collection or manually create requests to api_app endpoints
```

---

## Production Deployment

### Windows Deployment

#### Option 1: Use Gunicorn (Recommended)

```bash
# Install Gunicorn
pip install gunicorn

# Run with 4 workers
gunicorn -w 4 -b 0.0.0.0:5000 api_app:app

# Run in background (PowerShell)
Start-Job { python -m gunicorn -w 4 -b 0.0.0.0:5000 api_app:app }
```

#### Option 2: Use Windows Service

Create `run_service.py`:
```python
import sys
import os
from api_app import app

if __name__ == '__main__':
    os.environ['FLASK_ENV'] = 'production'
    app.run(host='0.0.0.0', port=5000, debug=False)
```

Use Task Scheduler or NSSM for service management:
```bash
# Install NSSM (Non-Sucking Service Manager)
# Download from: nssm.cc

# Create service
nssm install EmergencyAlertAPI python c:\Users\Dave\Documents\NixSafety\run_service.py

# Start service
nssm start EmergencyAlertAPI

# Stop service
nssm stop EmergencyAlertAPI
```

### Linux/macOS Deployment

```bash
# Install Gunicorn
pip install gunicorn

# Create systemd service file: /etc/systemd/system/alert-api.service
[Unit]
Description=Emergency Alert System API
After=network.target

[Service]
Type=notify
User=alerts
WorkingDirectory=/home/alerts/NixSafety
ExecStart=/home/alerts/NixSafety/venv/bin/gunicorn -w 4 api_app:app
Restart=always

[Install]
WantedBy=multi-user.target

# Start service
sudo systemctl start alert-api
sudo systemctl enable alert-api

# Check status
sudo systemctl status alert-api
```

### Docker Deployment

Create `Dockerfile`:
```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FLASK_ENV=production
ENV PORT=5000

EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "api_app:app"]
```

Build and run:
```bash
# Build image
docker build -t alert-api:latest .

# Run container
docker run -d \
  -p 5000:5000 \
  -v $(pwd)/emergency_alerts.db:/app/emergency_alerts.db \
  --env-file .env \
  --name alert-api \
  alert-api:latest

# Check logs
docker logs alert-api

# Stop container
docker stop alert-api
```

---

## Monitoring & Maintenance

### Logging

Enable logging in production:

```python
# Edit api_app.py
import logging
from logging.handlers import RotatingFileHandler

if not app.debug:
    if not os.path.exists('logs'):
        os.mkdir('logs')
    file_handler = RotatingFileHandler('logs/alert_api.log', maxBytes=10240000, backupCount=10)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    ))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.info('Emergency Alert System API started')
```

### Performance Monitoring

Monitor system health:
```bash
# Check background tasks status
curl http://localhost:5000/api/admin/background-jobs \
  -H "Authorization: Bearer <admin-token>"

# Check database size
ls -lh emergency_alerts.db

# Monitor process
# Windows:
tasklist | find "python"

# Linux:
ps aux | grep python
```

### Database Maintenance

```bash
# Analyze performance
sqlite3 emergency_alerts.db
> ANALYZE;
> .quit

# Vacuum database (cleanup)
sqlite3 emergency_alerts.db "VACUUM;"

# Check integrity
sqlite3 emergency_alerts.db "PRAGMA integrity_check;"
```

### Backup Strategy

```bash
# Daily backup (schedule with cron/Task Scheduler)
#!/bin/bash
BACKUP_DIR=/backups/alerts
DATE=$(date +%Y%m%d_%H%M%S)
cp emergency_alerts.db $BACKUP_DIR/emergency_alerts_$DATE.db
find $BACKUP_DIR -name "*.db" -mtime +30 -delete  # Keep 30 days
```

---

## Troubleshooting Deployment

### Port Already in Use

```bash
# Windows - Find and kill process on port 5000
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# Linux/macOS
lsof -i :5000
kill -9 <PID>
```

### Database Locked

```bash
# Check for open connections
sqlite3 emergency_alerts.db ".tables"

# Kill any stray processes
ps aux | grep python

# Reset database
rm emergency_alerts.db
python -c "from database import DatabaseManager; db = DatabaseManager(); db.init_database()"
```

### API Not Responding

```bash
# Check if server is running
curl http://localhost:5000/api/health

# Check logs
tail -f alerts.log

# Restart with debug enabled
FLASK_ENV=development FLASK_DEBUG=1 python api_app.py
```

### Memory Issues

```bash
# Check memory usage
# Windows:
tasklist /v | find "python"

# Linux:
top -p $(pgrep -f api_app.py)

# Optimize:
# - Reduce alert check interval
# - Implement pagination for large result sets
# - Archive old alerts to separate database
```

---

## Performance Tuning

### Database Optimization

```sql
-- Add indexes for faster queries
CREATE INDEX idx_alerts_timestamp ON alerts(timestamp);
CREATE INDEX idx_alerts_location ON alerts(location);
CREATE INDEX idx_alerts_severity ON alerts(severity);
CREATE INDEX idx_alerts_user_id ON alerts(user_id);
CREATE INDEX idx_notifications_user_id ON notifications(user_id);
CREATE INDEX idx_notifications_status ON notifications(status);
```

### API Optimization

```python
# In api_app.py - Enable caching
from flask_caching import Cache

cache = Cache(app, config={'CACHE_TYPE': 'simple'})

@app.route('/api/stats')
@cache.cached(timeout=300)  # Cache for 5 minutes
@require_auth
def get_statistics(request):
    # ...
```

### Alert Processing Optimization

```python
# In background_tasks.py - Batch processing
def _check_new_alerts(self):
    # Process in batches instead of individual alerts
    batch_size = 100
    results = self.db.fetch_all(query, limit=batch_size)
    # Process batch...
```

---

## Security Checklist

- [ ] Change SECRET_KEY to random string
- [ ] Use strong database password (if applicable)
- [ ] Enable HTTPS with SSL certificate
- [ ] Set CORS properly (restrict to known domains)
- [ ] Implement rate limiting (built-in for communications)
- [ ] Use app-specific password for Gmail (not account password)
- [ ] Keep dependencies updated: `pip list --outdated`
- [ ] Enable database encryption (SQLCipher)
- [ ] Use environment variables for all secrets
- [ ] Implement request signing for external APIs
- [ ] Regular security audits: `pip install safety && safety check`
- [ ] Monitor logs for suspicious activity
- [ ] Implement account lockout after failed attempts
- [ ] Use HTTPS in production
- [ ] Set secure session cookies

---

## Support & Resources

### Documentation Files

- [README.md](README.md) - Project overview
- [QUICKSTART.md](QUICKSTART.md) - 5-minute setup
- [TECHNICAL.md](TECHNICAL.md) - Architecture & design
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md) - API reference
- [CONFIGURATION.md](CONFIGURATION.md) - Configuration options
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Common issues

### Online Resources

- Flask Documentation: https://flask.palletsprojects.com/
- SQLite Documentation: https://www.sqlite.org/
- PyJWT Documentation: https://pyjwt.readthedocs.io/
- APScheduler Documentation: https://apscheduler.readthedocs.io/

### Getting Help

1. Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md) for common issues
2. Review logs in `alerts.log`
3. Run workflow test to identify failures
4. Check API health: `curl http://localhost:5000/api/health`
5. Review test output: `pytest tests/test_api.py -v`

---

**Deployment Guide Version**: 1.0  
**Last Updated**: January 2024  
**Status**: Production Ready 

