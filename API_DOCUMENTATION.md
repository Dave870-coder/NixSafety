# Emergency Alert System - REST API Documentation

## Overview

The Emergency Alert System provides a complete REST API for managing emergency incidents, alerts, notifications, and analytics. Built with Flask, it features JWT authentication, geolocation services, real-time notifications, and comprehensive analytics.

Maintenance note (2026-03-29): The desktop runtime also exposes an internal local phone broadcast interface used by QR scan flows. This internal interface is separate from the Flask REST API base URL documented in this file.

**API Version**: 2.0  
**Base URL**: `http://localhost:5000/api`

### Desktop Internal Phone Broadcast Interface (Non-Flask)

When a global alarm is activated in the desktop app, an embedded local HTTP service is used for phone alarm clients via QR code.

- `GET /phone-alarm` - phone emergency page with red bell UI
- `GET /phone-alarm/state` - JSON alarm state
- `GET /phone-alarm/siren.wav` - cached siren audio
- `GET /phone-alarm/health` - service health status

These routes are served on an ephemeral local port and are intended for LAN/desktop-session usage rather than public API integration.

---

## Quick Start

### 1. Installation & Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env

# Edit .env with your configuration:
# - SECRET_KEY: JWT secret key
# - SMTP settings: For email notifications
# - TWILIO settings: For SMS (optional)
# - Google Maps API key: For geolocation (optional)

# Initialize database
python -c "from database import DatabaseManager; db = DatabaseManager(); db.init_database()"

# Run the API server
python api_app.py
```

### 2. Test the System

```bash
# Run the complete workflow test
python workflow_test.py

# Run pytest suite
pytest tests/test_api.py -v
```

---

## Architecture

### Components

```

   Tkinter GUI     (Desktop Application)

  Flask REST API   (HTTP Endpoints)

  Service Layer    (Business Logic)
  - Auth         
  - Alerts       
  - Notifications
  - Analytics    
  - Geolocation  

 SQLite Database   (Persistence)

```

### Service Modules

| Module | Purpose |
|--------|---------|
| `auth_service.py` | JWT token generation & validation |
| `notification_engine.py` | Multi-channel notifications (console/log/email/SMS) |
| `analytics_service.py` | Dashboard statistics & reporting |
| `geolocation_service.py` | Location-based alert filtering & hotspot detection |
| `communication_service.py` | Email & SMS integration |
| `background_tasks.py` | Real-time alert processing |

---

## Authentication

### JWT Tokens

All endpoints (except `/api/health`) require JWT authentication:

```
Authorization: Bearer <token>
```

### Login Endpoint

**POST** `/api/auth/login`

```json
{
  "email": "user@example.com",
  "password": "securepassword"
}
```

**Response** (200):
```json
{
  "success": true,
  "token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "user_id": 1,
    "email": "user@example.com",
    "full_name": "User Name",
    "role": "user"
  }
}
```

### Registration Endpoint

**POST** `/api/auth/register`

```json
{
  "email": "newuser@example.com",
  "password": "securepassword",
  "full_name": "Full Name",
  "phone": "2348000000000",
  "location": "Ikeja"
}
```

**Response** (201):
```json
{
  "success": true,
  "message": "User registered successfully",
  "user_id": 1
}
```

### Token Refresh

**POST** `/api/auth/refresh`

Requires valid token in Authorization header.

**Response** (200):
```json
{
  "success": true,
  "token": "new_jwt_token"
}
```

---

## Alert Endpoints

### Get All Alerts

**GET** `/api/alerts?page=1&limit=20`

**Response** (200):
```json
{
  "success": true,
  "page": 1,
  "limit": 20,
  "total": 45,
  "alerts": [
    {
      "id": 1,
      "incident_type": "Traffic Accident",
      "location": "Third Mainland Bridge",
      "severity": "high",
      "description": "Multi-vehicle collision",
      "timestamp": "2024-01-15T14:30:00Z",
      "status": "active"
    }
  ]
}
```

### Get Specific Alert

**GET** `/api/alerts/{alert_id}`

**Response** (200):
```json
{
  "success": true,
  "alert": { /* alert object */ }
}
```

### Create Alert

**POST** `/api/alerts`

```json
{
  "incident_type": "Fire",
  "description": "Large fire in commercial building",
  "location": "Victoria Island",
  "severity": "critical",
  "latitude": 6.4344,
  "longitude": 3.4289
}
```

**Valid Incident Types**:
- Traffic Accident
- Fire
- Robbery
- Flood
- Medical Emergency
- Gas Leak
- Power Outage
- Water/Pipe Issues
- Violence/Assault
- Other

**Valid Severities**:
- low
- medium
- high
- critical

**Response** (201):
```json
{
  "success": true,
  "alert_id": 42,
  "message": "Alert created successfully",
  "alert": { /* alert object */ }
}
```

### Filter Alerts

**POST** `/api/alerts/filter`

```json
{
  "incident_type": "Fire",
  "severity": "critical",
  "location": "Lekki",
  "status": "active",
  "days": 7
}
```

**Response** (200):
```json
{
  "success": true,
  "filters_applied": {
    "incident_type": "Fire",
    "severity": "critical"
  },
  "count": 3,
  "alerts": [ /* filtered alerts */ ]
}
```

### Get Nearby Alerts

**POST** `/api/alerts/nearby`

```json
{
  "latitude": 6.5200,
  "longitude": 3.3800,
  "radius_km": 5
}
```

**Response** (200):
```json
{
  "success": true,
  "latitude": 6.5200,
  "longitude": 3.3800,
  "radius_km": 5,
  "count": 8,
  "alerts": [
    {
      "id": 1,
      "incident_type": "Traffic Accident",
      "location": "Ikeja",
      "severity": "high",
      "timestamp": "2024-01-15T14:30:00Z"
    }
  ]
}
```

### Update Alert Status

**PUT** `/api/alerts/{alert_id}`

```json
{
  "status": "resolved"
}
```

**Valid Statuses**:
- active
- resolved
- archived

**Response** (200):
```json
{
  "success": true,
  "message": "Alert status updated",
  "alert": { /* updated alert */ }
}
```

---

## Notification Endpoints

### Get Notifications

**GET** `/api/notifications?page=1&limit=20`

**Response** (200):
```json
{
  "success": true,
  "page": 1,
  "limit": 20,
  "total": 15,
  "notifications": [
    {
      "id": 1,
      "alert_id": 5,
      "message": "Emergency: Traffic Accident at Third Mainland Bridge",
      "status": "unread",
      "created_at": "2024-01-15T14:35:00Z"
    }
  ]
}
```

### Mark as Read

**POST** `/api/notifications/{notification_id}/read`

**Response** (200):
```json
{
  "success": true,
  "message": "Notification marked as read"
}
```

---

## Analytics Endpoints

### Get Statistics

**GET** `/api/stats`

**Response** (200):
```json
{
  "success": true,
  "statistics": {
    "system_overview": {
      "total_users": 156,
      "total_alerts": 423,
      "active_alerts": 12,
      "resolved_today": 8
    },
    "alert_metrics": {
      "critical_count": 45,
      "high_count": 89,
      "medium_count": 156,
      "low_count": 133
    },
    "severity_distribution": {
      "critical": 10.6,
      "high": 21.0,
      "medium": 36.9,
      "low": 31.5
    },
    "incident_type_distribution": {
      "Traffic Accident": 15.2,
      "Fire": 8.9,
      "Robbery": 5.4
    },
    "user_metrics": {
      "total_users": 156,
      "verified_emails": 142,
      "active_last_7_days": 94
    },
    "recent_alerts": [ /* last 5 alerts */ ],
    "top_locations": [
      {
        "location": "Third Mainland Bridge",
        "count": 23,
        "percentage": 5.4
      }
    ],
    "recent_7_days": [
      {
        "date": "2024-01-10",
        "alert_count": 18
      }
    ],
    "notification_metrics": {
      "total_sent": 1200,
      "email_count": 800,
      "sms_count": 400
    }
  }
}
```

### Get Location Hotspots

**GET** `/api/stats/locations?limit=10`

**Response** (200):
```json
{
  "success": true,
  "hotspots": [
    {
      "location": "Third Mainland Bridge",
      "incident_count": 45,
      "center_latitude": 6.4650,
      "center_longitude": 3.4150,
      "risk_level": "high"
    }
  ]
}
```

### Get Safe Locations

**GET** `/api/stats/safe-locations?limit=10`

**Response** (200):
```json
{
  "success": true,
  "safe_locations": [
    {
      "location": "Gbagada",
      "incident_count": 2,
      "safety_score": 90
    }
  ]
}
```

---

## Geolocation Endpoints

### Get All Locations

**GET** `/api/locations`

**Response** (200):
```json
{
  "success": true,
  "locations": {
    "Ikeja": {"lat": 6.5833, "lon": 3.3333},
    "Victoria Island": {"lat": 6.4344, "lon": 3.4289},
    "Lekki": {"lat": 6.4280, "lon": 3.5893},
    ...
  }
}
```

### Get Location Stats

**GET** `/api/locations/{location_name}/stats`

**Response** (200):
```json
{
  "success": true,
  "location_stats": {
    "location": "Ikeja",
    "total_alerts": 34,
    "critical": 5,
    "high": 8,
    "medium": 12,
    "low": 9,
    "risk_level": "medium"
  }
}
```

---

## Admin Endpoints

### Get Background Jobs (Admin Only)

**GET** `/api/admin/background-jobs`

**Response** (200):
```json
{
  "success": true,
  "background_jobs": {
    "is_running": true,
    "total_jobs": 4,
    "jobs": [
      {
        "id": "check_new_alerts",
        "name": "Check for new alerts",
        "next_run_time": "2024-01-15T15:32:00"
      }
    ]
  }
}
```

### Start Background Tasks (Admin Only)

**POST** `/api/admin/background-tasks/start`

**Response** (200):
```json
{
  "success": true,
  "message": "Background tasks started",
  "jobs": { /* jobs info */ }
}
```

### Stop Background Tasks (Admin Only)

**POST** `/api/admin/background-tasks/stop`

**Response** (200):
```json
{
  "success": true,
  "message": "Background tasks stopped"
}
```

---

## Health Check

### API Status

**GET** `/api/health` (No authentication required)

**Response** (200):
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T14:35:22Z",
  "database": "connected"
}
```

---

## Error Handling

All errors return appropriate HTTP status codes with descriptive messages:

```json
{
  "error": "Error description"
}
```

### Common Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden (Admin access required) |
| 404 | Not Found |
| 500 | Internal Server Error |
| 503 | Service Unavailable |

---

## Example Workflows

### Workflow 1: Report an Emergency

```python
import requests

BASE_URL = "http://localhost:5000/api"

# 1. Login
login_response = requests.post(f"{BASE_URL}/auth/login", json={
    "email": "responder@example.com",
    "password": "secure_password"
})
token = login_response.json()['token']
headers = {"Authorization": f"Bearer {token}"}

# 2. Report incident
alert = requests.post(f"{BASE_URL}/alerts", headers=headers, json={
    "incident_type": "Traffic Accident",
    "description": "Major pileup blocking all lanes",
    "location": "Third Mainland Bridge",
    "severity": "critical",
    "latitude": 6.4650,
    "longitude": 3.4150
})

alert_id = alert.json()['alert_id']
print(f"Alert reported: {alert_id}")

# 3. Get statistics
stats = requests.get(f"{BASE_URL}/stats", headers=headers)
print(stats.json()['statistics'])
```

### Workflow 2: Search for Nearby Alerts

```python
# Get alerts within 5km radius
nearby = requests.post(f"{BASE_URL}/alerts/nearby", 
    headers=headers,
    json={
        "latitude": 6.5200,
        "longitude": 3.3800,
        "radius_km": 5
    }
)

for alert in nearby.json()['alerts']:
    print(f"{alert['incident_type']} at {alert['location']}")
```

### Workflow 3: Monitor Alert Hotspots

```python
# Get most dangerous locations
hotspots = requests.get(f"{BASE_URL}/stats/locations", headers=headers)

for hotspot in hotspots.json()['hotspots']:
    print(f"{hotspot['location']}: {hotspot['incident_count']} incidents")
    print(f"  Risk Level: {hotspot['risk_level']}")

# Get safest locations
safe = requests.get(f"{BASE_URL}/stats/safe-locations", headers=headers)
print("Safe areas:", [s['location'] for s in safe.json()['safe_locations']])
```

---

## Background Tasks

The system runs automatic background tasks:

| Task | Interval | Purpose |
|------|----------|---------|
| Alert Check | 2 minutes | Check for new alerts and trigger notifications |
| Cleanup | 6 hours | Remove old notifications (>30 days) |
| Health Check | 30 minutes | Monitor system health |
| Daily Report | 24 hours | Generate daily statistics |

---

## Rate Limiting

Communication service implements rate limiting:
- **Window**: 1 hour (3600 seconds)
- **Max Messages**: 5 per user per hour
- **Channels**: Email & SMS are separately tracked

---

## Environment Variables

```
# Flask
FLASK_ENV=development|production
DEBUG=True|False
SECRET_KEY=your-secret-key-here
PORT=5000

# Database
DATABASE_PATH=./emergency_alerts.db

# JWT
JWT_EXPIRY_HOURS=24
JWT_ALGORITHM=HS256

# Email (SMTP)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SENDER_EMAIL=your-email@gmail.com
SENDER_PASSWORD=app-specific-password

# Twilio (Optional)
TWILIO_ACCOUNT_SID=your-sid
TWILIO_AUTH_TOKEN=your-token
TWILIO_PHONE_NUMBER=+1234567890

# Google Maps (Optional)
GOOGLE_MAPS_API_KEY=your-api-key

# Logging
LOG_LEVEL=INFO
LOG_FILE=alerts.log

# Alert Settings
ALERT_CHECK_INTERVAL_MINUTES=2
NOTIFICATION_CLEANUP_DAYS=30
RATE_LIMIT_WINDOW_SECONDS=3600
RATE_LIMIT_MAX_PER_WINDOW=5
```

---

## Testing

### Run Unit Tests

```bash
pytest tests/test_api.py -v
```

### Run Integration Tests

```bash
pytest tests/test_api.py::TestIntegration -v
```

### Run Complete Workflow Test

```bash
# Make sure API is running first
python api_app.py &

# Then run workflow test
python workflow_test.py
```

---

## Deployment

### Production Checklist

- [ ] Change `SECRET_KEY` in .env
- [ ] Set `DEBUG=False`
- [ ] Configure SMTP for real email sending
- [ ] Set up Twilio credentials (if using SMS)
- [ ] Use production-grade WSGI server (Gunicorn)
- [ ] Enable HTTPS
- [ ] Set up database backups
- [ ] Configure logging to persistent storage
- [ ] Set up monitoring/alerts

### Deploy with Gunicorn

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 api_app:app
```

---

## Support & Troubleshooting

### Common Issues

**1. "API not reachable"**
- Ensure Flask server is running: `python api_app.py`
- Check port is not blocked: Default is 5000
- Verify firewall settings

**2. "Invalid token"**
- Token may have expired (default 24 hours)
- Use `/api/auth/refresh` to get new token
- Ensure token format is `Bearer <token>`

**3. "Database locked"**
- Close other database connections
- Check database file permissions
- Restart the API server

**4. "Email not sent"**
- Verify SMTP credentials in .env
- Enable "Less secure apps" for Gmail accounts
- Use app-specific password, not regular password

---

## API Summary

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/auth/register` | Register new user |
| POST | `/auth/login` | Login & get token |
| POST | `/auth/refresh` | Refresh token |
| GET | `/alerts` | List all alerts |
| GET | `/alerts/{id}` | Get specific alert |
| POST | `/alerts` | Create alert |
| PUT | `/alerts/{id}` | Update alert status |
| POST | `/alerts/filter` | Filter alerts |
| POST | `/alerts/nearby` | Get nearby alerts |
| GET | `/notifications` | Get notifications |
| POST | `/notifications/{id}/read` | Mark as read |
| GET | `/stats` | Get statistics |
| GET | `/stats/locations` | Get hotspots |
| GET | `/stats/safe-locations` | Get safe locations |
| GET | `/locations` | List all locations |
| GET | `/locations/{name}/stats` | Location statistics |
| GET | `/health` | Health check |

---

**Last Updated**: January 2024  
**API Version**: 2.0  
**Status**: Production Ready 

