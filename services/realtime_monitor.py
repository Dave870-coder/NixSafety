"""
Real-time Monitor Service
Polls database for newly verified alerts and broadcasts callbacks to local app instances
"""

from __future__ import annotations

import threading
import time
from typing import Callable, Set

from database import DatabaseManager
from models import Alert


class RealtimeMonitorService:
    """Offline simulated real-time monitor using database polling."""

    def __init__(self, db_manager: DatabaseManager, poll_seconds: int = 3):
        self.db = db_manager
        self.poll_seconds = max(1, poll_seconds)
        self._running = False
        self._thread = None
        self._seen_verified_ids: Set[int] = set()
        self._last_alarm_control_version = -1

    def start(
        self,
        on_verified_alert: Callable[[Alert], None],
        on_alarm_control_change: Callable[[dict], None] | None = None,
    ):
        if self._running:
            return
        # Prime known IDs and alarm version so launch does not replay old alarms/events.
        existing = self.db.fetch_all(
            """
            SELECT id
            FROM alerts
            WHERE LOWER(status) = 'verified' OR LOWER(verification_status) = 'verified'
            """
        )
        self._seen_verified_ids = {int(row[0]) for row in existing}

        if on_alarm_control_change is not None:
            row = self.db.fetch_one("SELECT version FROM alarm_control WHERE id = 1")
            self._last_alarm_control_version = int(row[0] or 0) if row else -1

        self._running = True
        self._thread = threading.Thread(
            target=self._loop,
            args=(on_verified_alert, on_alarm_control_change),
            daemon=True,
        )
        self._thread.start()

    def stop(self):
        self._running = False

    def _loop(
        self,
        on_verified_alert: Callable[[Alert], None],
        on_alarm_control_change: Callable[[dict], None] | None,
    ):
        while self._running:
            try:
                self._poll_alarm_control(on_alarm_control_change)

                rows = self.db.fetch_all(
                    """
                    SELECT id, user_id, incident_type, description, location,
                          street_address, zip_code,
                          latitude, longitude, photo_path, severity, timestamp, status,
                           verification_status, verification_note, verified_by, verified_at,
                           escalated_to_government, escalated_at
                    FROM alerts
                    WHERE LOWER(status) = 'verified' OR LOWER(verification_status) = 'verified'
                    ORDER BY id DESC
                    LIMIT 100
                    """
                )

                for row in rows:
                    alert_id = int(row[0])
                    if alert_id in self._seen_verified_ids:
                        continue

                    alert = Alert(
                        id=row[0],
                        user_id=row[1],
                        incident_type=row[2],
                        description=row[3],
                        location=row[4],
                        street_address=row[5],
                        zip_code=row[6],
                        latitude=row[7],
                        longitude=row[8],
                        photo_path=row[9],
                        severity=row[10],
                        timestamp=row[11],
                        status=row[12],
                        verification_status=row[13],
                        verification_note=row[14],
                        verified_by=row[15],
                        verified_at=row[16],
                        escalated_to_government=bool(row[17]),
                        escalated_at=row[18],
                    )
                    self._seen_verified_ids.add(alert_id)
                    on_verified_alert(alert)

                time.sleep(self.poll_seconds)
            except Exception:
                time.sleep(self.poll_seconds)

    def _poll_alarm_control(self, on_alarm_control_change: Callable[[dict], None] | None):
        if on_alarm_control_change is None:
            return

        row = self.db.fetch_one(
            """
            SELECT alarm_active, alert_id, severity, source, reason, requested_by, updated_at, version
            FROM alarm_control
            WHERE id = 1
            """
        )
        if not row:
            return

        version = int(row[7] or 0)
        if version == self._last_alarm_control_version:
            return

        self._last_alarm_control_version = version
        on_alarm_control_change(
            {
                'alarm_active': bool(row[0]),
                'alert_id': row[1],
                'severity': row[2],
                'source': row[3],
                'reason': row[4],
                'requested_by': row[5],
                'updated_at': row[6],
                'version': version,
            }
        )
