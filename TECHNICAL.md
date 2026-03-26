# Technical Overview

## System Design
NixSafety uses a layered desktop architecture:
- presentation layer: Tkinter UI modules in ui/
- service layer: business logic in services/
- data access layer: DatabaseManager in database.py
- persistence layer: SQLite database

## Important Runtime Components
- app.py: startup checks, role activation, tabs, alarm controls, background tasks
- services/alert_service.py: incident lifecycle and metrics
- services/alarm_engine.py: local siren and global alarm state
- services/notification_service.py: role/user notification routing
- services/realtime_monitor.py: polling callbacks for alert/alarm changes
- services/government_report_service.py: TXT and PDF export
- services/voice_alert_service.py: text-to-speech alerts

## Data Integrity
- SQLite foreign keys are enabled
- service-level checks prevent invalid references
- delete flows use dependency-safe ordering

## Performance and Startup
- lazy UI tab loading
- deferred background service startup after first paint
- reduced initial query cost for dashboard metrics

## Supported Platforms
- Windows
- Linux
- macOS

## Removed Components
- external transport and pairing subsystem removed

