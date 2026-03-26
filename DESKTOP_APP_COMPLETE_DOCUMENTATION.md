# NixSafety Desktop App - Complete Technical and User Documentation

## 1. Project Overview
NixSafety is an offline-capable desktop emergency management system that supports the full incident lifecycle:

1. Citizens report incidents.
2. Community Security verifies, disapproves, or escalates incidents.
3. Government Security processes escalations and deploys response workflows.


## 2. Technology Stack

### 2.1 Core Technologies
- Language: Python 3.10+
- Desktop UI: Tkinter + ttk
- Database: SQLite (local file database)
- Local persistence: `emergency_alerts.db`

### 2.2 Main Python Libraries
- `tkinterdnd2`: drag-and-drop for incident photo uploads
- `Pillow`: image preview/thumbnail rendering
- `reportlab`: government report export (PDF/text workflows)
- `APScheduler`: scheduling/background operations support
- `requests`: external communication integrations

- Protocol: line-delimited JSON over UTF-8
- Default channel: 7
- Runtime scaling: configurable max client capacity (5/8/12/20)

## 3. High-Level Architecture

### 3.1 Layered Design
- Presentation Layer: UI components in `ui/`
- Service Layer: business logic and workflows in `services/`
- Data Layer: SQLite access via `database.py`
- Domain Models: entities in `models/`

### 3.2 Main Entry and Runtime Wiring
- Entry point: `app.py`
- App bootstrap initializes:
  - Database manager
  - User, alert, notification services
  - Alarm engine
  - Realtime monitor service
  - Government report service

## 4. Core Modules and Responsibilities

### 4.1 Application Shell
- `app.py`
  - Role-aware navigation and dashboard composition
  - Security alarm trigger controls (Start/Stop)
  - Command center and readiness checks

### 4.2 Data Access
- `database.py`
  - SQLite connection management
  - Query execution utilities

### 4.3 Domain Models
- `models/user.py`
- `models/alert.py`
- `models/notification.py`

### 4.4 Services
- `services/user_service.py`: profile and role operations
- `services/alert_service.py`: report/verify/escalate/deploy and queue logic
- `services/notification_service.py`: notification lifecycle
- `services/alarm_engine.py`: local desktop siren and alarm state
- `services/government_report_service.py`: export/report generation
- `services/realtime_monitor.py`: polling and callback updates

### 4.5 UI Modules
- `ui/reporting_ui.py`: citizen incident submission workflow
- `ui/alerts_viewer_ui.py`: verification/disapproval/deletion/deployment operations
- `ui/notifications_ui.py`: notification center

## 5. User Roles and Feature Map

### 5.1 Citizen
- Submit incident reports
- Attach optional photos
- View dashboard insights and notifications

### 5.2 Community Security
- Access verification queue
- Verify/disapprove alerts
- Start/stop emergency alarm broadcast

### 5.3 Government Security
- Manage escalated incident queue
- Run deployment and command workflows
- Start/stop emergency alarm broadcast
- Generate official response reports


### 6.1 Offline Principle

### 6.2 Runtime Flow
3. Receiver sends `REGISTER` payload.
4. Security operator clicks Start Alarm or Stop Alarm.
5. Desktop broadcasts JSON event to all connected receivers.

### 6.3 Broadcast Events
- `ALARM_STARTED`
- `ALARM_STOPPED`
- `SERVER_BUSY` (when capacity is exceeded)

### 6.4 Monitoring and Diagnostics
- Connected devices
- Last event sent
- Delivery attempts/success ratio
- Delivery success rate
- Current capacity badge
- Last socket error (if any)

## 7. Installation and Setup

### 7.1 Windows Setup
```powershell
cd C:\Users\Dave\Documents\NixSafety
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

### 7.2 One-Click Windows Launch
- Run `Start_NixSafety_Desktop.bat`

### 7.3 Linux/macOS Setup
```bash
cd /path/to/NixSafety
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python app.py
```

## 8. End-to-End Functional Workflow

### 8.1 Incident Lifecycle
1. Citizen submits report.
2. Community Security reviews and verifies/disapproves.
3. Verified high-risk incidents can trigger alarm and escalate.
4. Government Security executes response and reporting.

### 8.2 Alarm Lifecycle
1. Security clicks Start Alarm.
2. Local desktop alarm engine activates.
4. Security clicks Stop Alarm.
5. Receivers get `ALARM_STOPPED` and stop playback.

## 9. Verification and Quality Checks

### 9.1 Static Checks
```powershell
```

### 9.2 Full Project Diagnostics
Use VS Code Problems/diagnostics to ensure no Python parse/type issues.

### 9.3 Runtime Demo Validation
- Trigger Start/Stop alarm
- Confirm receiver devices react immediately
- Confirm monitor delivery success updates

## 10. Troubleshooting Guide


### 10.2 Alarm Trigger Sends to Zero Devices
- Pair receivers with host PC first
- Ensure receiver sends `REGISTER`

### 10.3 Receiver Disconnects
- Keep devices in range
- Disable aggressive battery optimization on receiver phone
- Implement receiver reconnect loop (recommended: 2-second retry)

## 11. Security and Operational Controls
- Role-based access on verification and alarm operations
- Security-only Start/Stop Alarm controls
- Verification and disapproval controls in queue management
- Delete controls for security incident moderation

## 12. Hackathon Demo Script (Recommended)
1. Start desktop app.
2. Switch between Citizen and Security profiles.
3. Submit a citizen incident report.
4. Verify the incident in community security queue.
6. Trigger Start Alarm and show receiver activation.
7. Trigger Stop Alarm and show receiver stop.
8. Open command center and readiness audit.
9. Generate/report output for government workflow.

## 13. Build/Extension Notes
- Keep service-layer logic independent from UI for easier testing.
- Preserve offline-first alarm path for field reliability.
- Maintain platform-aware dependency markers in `requirements.txt`.

## 14. Key Project Files
- `app.py`
- `database.py`
- `requirements.txt`
- `services/alarm_engine.py`
- `services/alert_service.py`
- `ui/dashboard_ui.py`
- `ui/reporting_ui.py`
- `ui/alerts_viewer_ui.py`
- `DESKTOP_APP_README.md`

---
This document provides complete developer and operator guidance for running, testing, and presenting the NixSafety desktop application in competition environments.
