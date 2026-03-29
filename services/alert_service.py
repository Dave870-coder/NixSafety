"""
Alert Management Service
Handles citizen reports, community verification, government escalation, and responder controls
"""

from typing import Optional, List
from database import DatabaseManager
from models import Alert


class AlertService:
    """Service for alert-related operations"""

    DEMO_USER_EMAILS = (
        'john.smith@email.com',
        'maria.garcia@email.com',
        'ahmed.hassan@email.com',
        'sarah.williams@email.com',
        'david.chen@email.com',
    )

    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def _row_to_alert(self, row) -> Alert:
        return Alert(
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

    def _select_base_query(self) -> str:
        return """
            SELECT id, user_id, incident_type, description, location,
                   street_address, zip_code,
                   latitude, longitude, photo_path, severity, timestamp, status,
                   verification_status, verification_note, verified_by, verified_at,
                   escalated_to_government, escalated_at
            FROM alerts
        """

    @staticmethod
    def _severity_rank(severity: str) -> int:
        mapping = {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}
        return mapping.get((severity or 'medium').lower(), 2)

    def _non_demo_filter_clause(self, table_alias: str = 'alerts') -> str:
        """SQL predicate that hides non-production/demo-like records from operational views."""
        prefix = f'{table_alias}.' if table_alias else ''
        email_list = ', '.join(f"'{email}'" for email in self.DEMO_USER_EMAILS)
        return f"""
            AND {prefix}user_id NOT IN (
                SELECT id FROM users WHERE LOWER(email) IN ({email_list})
            )
            AND LOWER(COALESCE({prefix}incident_type, '')) NOT LIKE '%demo%'
            AND LOWER(COALESCE({prefix}incident_type, '')) NOT LIKE '%sample%'
            AND LOWER(COALESCE({prefix}incident_type, '')) NOT LIKE '%test%'
            AND LOWER(COALESCE({prefix}description, '')) NOT LIKE '%demo%'
            AND LOWER(COALESCE({prefix}description, '')) NOT LIKE '%sample%'
            AND LOWER(COALESCE({prefix}description, '')) NOT LIKE '%test%'
        """

    def purge_demo_alerts(self) -> int:
        """Delete alerts generated from known demo users to keep production dashboards clean."""
        demo_rows = self.db.fetch_all(
            f"""
            SELECT id
            FROM alerts
            WHERE user_id IN (
                SELECT id FROM users WHERE LOWER(email) IN ({', '.join(f"'{email}'" for email in self.DEMO_USER_EMAILS)})
            )
            """
        )

        deleted = 0
        for (alert_id,) in demo_rows:
            success, _ = self.delete_alert(int(alert_id))
            if success:
                deleted += 1
        return deleted

    def _get_user_role(self, user_id: int) -> Optional[str]:
        row = self.db.fetch_one('SELECT role FROM users WHERE id = ?', (user_id,))
        if not row:
            return None
        return (row[0] or '').strip().lower() or None

    def _auto_escalate_severity(self, location: str, base_severity: str) -> str:
        """Escalate severity if multiple recent alerts occur in same location."""
        ordering = ['low', 'medium', 'high', 'critical']
        try:
            idx = ordering.index((base_severity or 'medium').lower())
        except ValueError:
            idx = 1

        recent_count = self.db.fetch_one(
            """
            SELECT COUNT(*)
            FROM alerts
            WHERE LOWER(location) = LOWER(?)
              AND datetime(COALESCE(created_at, timestamp)) > datetime('now', '-30 minutes')
            """,
            (location,),
        )
        count = recent_count[0] if recent_count else 0

        if count >= 3 and idx < len(ordering) - 1:
            idx += 1
        if count >= 5:
            idx = len(ordering) - 1

        return ordering[idx]

    def _is_rate_limited(self, user_id: int, max_reports: int = 5, window_minutes: int = 10) -> bool:
        """Basic anti-spam guard for high traffic periods."""
        row = self.db.fetch_one(
            """
            SELECT COUNT(*)
            FROM alerts
            WHERE user_id = ?
              AND datetime(COALESCE(created_at, timestamp)) > datetime('now', '-' || ? || ' minutes')
            """,
            (user_id, window_minutes),
        )
        count = row[0] if row else 0
        return count >= max_reports

    def _find_recent_duplicate(self, user_id: int, incident_type: str, location: str, minutes: int = 15) -> Optional[int]:
        """Detect duplicate reports from same reporter and location window."""
        row = self.db.fetch_one(
            """
            SELECT id
            FROM alerts
            WHERE user_id = ?
              AND LOWER(incident_type) = LOWER(?)
              AND LOWER(location) = LOWER(?)
              AND datetime(COALESCE(created_at, timestamp)) > datetime('now', '-' || ? || ' minutes')
            ORDER BY COALESCE(created_at, timestamp) DESC
            LIMIT 1
            """,
            (user_id, incident_type.strip(), location.strip(), minutes),
        )
        return row[0] if row else None

    def report_incident(
        self,
        user_id: int,
        incident_type: str,
        description: str,
        location: str,
        street_address: str = None,
        zip_code: str = None,
        latitude: float = None,
        longitude: float = None,
        severity: str = 'medium',
        photo_path: str = None,
        identity_documents: Optional[List[dict]] = None,
    ) -> tuple[bool, str, Optional[int]]:
        """Citizen submits report with optional photo evidence."""
        if not incident_type or len(incident_type.strip()) < 2:
            return False, '[ERROR] Incident type required', None

        if not description or len(description.strip()) < 5:
            return False, '[ERROR] Description must be at least 5 characters', None

        if not location or len(location.strip()) < 2:
            return False, '[ERROR] Location required', None

        if self._is_rate_limited(user_id=user_id):
            return False, '[ERROR] Too many reports submitted. Please wait a few minutes before sending more reports.', None

        duplicate_id = self._find_recent_duplicate(user_id=user_id, incident_type=incident_type, location=location)
        if duplicate_id:
            return False, f'[ERROR] Similar report already exists (Alert #{duplicate_id}). Community security is already reviewing it.', duplicate_id

        if severity not in ['low', 'medium', 'high', 'critical']:
            severity = 'medium'

        severity = self._auto_escalate_severity(location, severity)

        query = """
            INSERT INTO alerts
            (user_id, incident_type, description, location, street_address, zip_code, latitude, longitude, photo_path,
             severity, status, verification_status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', 'pending', CURRENT_TIMESTAMP)
        """
        alert_id = self.db.execute_insert(
            query,
            (
                user_id,
                incident_type,
                description,
                location,
                (street_address or None),
                (zip_code or None),
                latitude,
                longitude,
                photo_path,
                severity,
            ),
        )

        if not alert_id:
            return False, '[ERROR] Failed to report incident', None
        if alert_id:
            self.log_alert_action(alert_id, 'reported', f'Citizen {user_id} submitted incident')
            if identity_documents:
                self.attach_alert_documents(alert_id=alert_id, uploaded_by=user_id, documents=identity_documents)
        return True, '[OK] Incident reported and queued for community verification', alert_id

    def attach_alert_document(self, alert_id: int, document_type: str, file_path: str, uploaded_by: int) -> bool:
        """Attach one identity/evidence document to an alert."""
        if not document_type or not file_path:
            return False
        
        # Validate alert exists
        alert_exists = self.db.fetch_one("SELECT id FROM alerts WHERE id = ?", (alert_id,))
        if not alert_exists:
            print(f"[ERROR] Alert #{alert_id} not found - document attachment failed")
            return False
        
        # Validate user exists
        user_exists = self.db.fetch_one("SELECT id FROM users WHERE id = ?", (uploaded_by,))
        if not user_exists:
            print(f"[ERROR] User #{uploaded_by} not found - document attachment failed")
            return False

        return self.db.execute_query(
            """
            INSERT INTO alert_documents (alert_id, document_type, file_path, uploaded_by)
            VALUES (?, ?, ?, ?)
            """,
            (alert_id, document_type.strip(), file_path.strip(), uploaded_by),
        )

    def attach_alert_documents(self, alert_id: int, uploaded_by: int, documents: List[dict]) -> int:
        """Attach multiple documents to an alert and return count saved."""
        saved = 0
        for item in documents:
            doc_type = (item or {}).get('document_type')
            file_path = (item or {}).get('file_path')
            if self.attach_alert_document(alert_id, doc_type, file_path, uploaded_by):
                saved += 1
        if saved:
            self.log_alert_action(alert_id, 'documents_uploaded', f'{saved} document(s) uploaded by user {uploaded_by}')
        return saved

    def get_alert_documents(self, alert_id: int) -> List[dict]:
        """Fetch all uploaded identity/evidence documents for an alert."""
        rows = self.db.fetch_all(
            """
            SELECT id, document_type, file_path, uploaded_by, verification_status,
                   verified_by, verified_at, verification_note, uploaded_at
            FROM alert_documents
            WHERE alert_id = ?
            ORDER BY uploaded_at DESC
            """,
            (alert_id,),
        )
        return [
            {
                'id': row[0],
                'document_type': row[1],
                'file_path': row[2],
                'uploaded_by': row[3],
                'verification_status': row[4],
                'verified_by': row[5],
                'verified_at': row[6],
                'verification_note': row[7],
                'uploaded_at': row[8],
            }
            for row in rows
        ]

    def _has_required_identity_for_severity(self, alert: Alert) -> bool:
        """Identity document checks are disabled for citizen report privacy."""
        return True

    def get_identity_badge(self, alert: Alert) -> str:
        """Return neutral badge now that identity verification is not required."""
        return 'N/A'

    def verify_alert_documents(self, alert_id: int, verifier_id: int, note: str = '') -> tuple[bool, str]:
        """Mark all pending alert documents as verified by security."""
        docs = self.get_alert_documents(alert_id)
        if not docs:
            return False, '[ERROR] No uploaded documents found for this report.'

        success = self.db.execute_query(
            """
            UPDATE alert_documents
            SET verification_status = 'verified',
                verified_by = ?,
                verified_at = CURRENT_TIMESTAMP,
                verification_note = ?
            WHERE alert_id = ?
            """,
            (verifier_id, note, alert_id),
        )
        if not success:
            return False, '[ERROR] Failed to verify uploaded documents.'

        self.log_alert_action(alert_id, 'documents_verified', f'Documents verified by user {verifier_id}')
        return True, '[OK] Uploaded identity/evidence documents verified.'

    def get_alert_by_id(self, alert_id: int) -> Optional[Alert]:
        query = self._select_base_query() + ' WHERE id = ?'
        result = self.db.fetch_one(query, (alert_id,))
        return self._row_to_alert(result) if result else None

    def get_all_alerts(self, limit: int = None) -> List[Alert]:
        query = self._select_base_query() + f' WHERE 1=1 {self._non_demo_filter_clause()} ORDER BY timestamp DESC'
        if limit:
            query += f' LIMIT {limit}'
        return [self._row_to_alert(row) for row in self.db.fetch_all(query)]

    def get_alerts_by_type(self, incident_type: str) -> List[Alert]:
        query = self._select_base_query() + f' WHERE incident_type = ? {self._non_demo_filter_clause()} ORDER BY timestamp DESC'
        return [self._row_to_alert(row) for row in self.db.fetch_all(query, (incident_type,))]

    def get_alerts_by_location(self, location: str) -> List[Alert]:
        query = self._select_base_query() + f' WHERE LOWER(location) LIKE ? {self._non_demo_filter_clause()} ORDER BY timestamp DESC'
        return [self._row_to_alert(row) for row in self.db.fetch_all(query, (f'%{location.lower()}%',))]

    def get_alerts_by_severity(self, severity: str) -> List[Alert]:
        query = self._select_base_query() + f' WHERE severity = ? {self._non_demo_filter_clause()} ORDER BY timestamp DESC'
        return [self._row_to_alert(row) for row in self.db.fetch_all(query, (severity,))]

    def get_recent_alerts(self, hours: int = 24) -> List[Alert]:
        query = self._select_base_query() + """
            WHERE datetime(timestamp) > datetime('now', '-' || ? || ' hours')
        """ + self._non_demo_filter_clause() + """
            ORDER BY timestamp DESC
        """
        return [self._row_to_alert(row) for row in self.db.fetch_all(query, (hours,))]

    def get_alerts_for_verification(self) -> List[Alert]:
        """Community security queue: pending reports only."""
        query = self._select_base_query() + """
            WHERE (LOWER(status) = 'pending' OR LOWER(verification_status) = 'pending')
        """ + self._non_demo_filter_clause() + """
            ORDER BY timestamp DESC
        """
        return [self._row_to_alert(row) for row in self.db.fetch_all(query)]

    def get_alerts_for_verification_paginated(
        self,
        limit: int = 50,
        offset: int = 0,
        severity: Optional[str] = None,
        location_filter: Optional[str] = None,
    ) -> tuple[List[Alert], int]:
        """Paginated verification queue for large report volumes."""
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)

        where = "WHERE (LOWER(status) = 'pending' OR LOWER(verification_status) = 'pending')"
        where += self._non_demo_filter_clause()
        params: list = []

        if severity:
            where += ' AND LOWER(severity) = LOWER(?)'
            params.append(severity)

        if location_filter:
            where += ' AND LOWER(location) LIKE ?'
            params.append(f'%{location_filter.lower()}%')

        total_row = self.db.fetch_one(f'SELECT COUNT(*) FROM alerts {where}', tuple(params))
        total = total_row[0] if total_row else 0

        query = self._select_base_query() + f' {where} ORDER BY timestamp DESC LIMIT ? OFFSET ?'
        params.extend([safe_limit, safe_offset])
        rows = self.db.fetch_all(query, tuple(params))
        return [self._row_to_alert(row) for row in rows], total

    def get_escalated_alerts(self) -> List[Alert]:
        """Government dashboard queue."""
        query = self._select_base_query() + """
            WHERE escalated_to_government = 1
        """ + self._non_demo_filter_clause() + """
            ORDER BY escalated_at DESC, timestamp DESC
        """
        return [self._row_to_alert(row) for row in self.db.fetch_all(query)]

    def get_escalated_alerts_paginated(self, limit: int = 50, offset: int = 0) -> tuple[List[Alert], int]:
        """Paginated government queue for large incident backlogs."""
        safe_limit = max(1, min(limit, 200))
        safe_offset = max(0, offset)

        total_row = self.db.fetch_one(
            f"SELECT COUNT(*) FROM alerts WHERE escalated_to_government = 1 {self._non_demo_filter_clause()}"
        )
        total = total_row[0] if total_row else 0

        query = self._select_base_query() + """
            WHERE escalated_to_government = 1
        """ + self._non_demo_filter_clause() + """
            ORDER BY escalated_at DESC, timestamp DESC
            LIMIT ? OFFSET ?
        """
        rows = self.db.fetch_all(query, (safe_limit, safe_offset))
        return [self._row_to_alert(row) for row in rows], total

    def verify_alert(self, alert_id: int, guard_user_id: int, approved: bool, note: str = '') -> tuple[bool, str]:
        """Community security verifies a citizen report."""
        status = 'verified' if approved else 'rejected'

        verifier_role = self._get_user_role(guard_user_id)
        if verifier_role not in {'community_security', 'government_security'}:
            return False, '[ERROR] Only community or government security officers can verify reports'

        alert = self.get_alert_by_id(alert_id)
        if not alert:
            return False, '[ERROR] Alert not found'

        query = """
            UPDATE alerts
            SET verification_status = ?,
                verification_note = ?,
                verified_by = ?,
                verified_at = CURRENT_TIMESTAMP,
                status = ?,
                assigned_to = CASE WHEN ? = 1 THEN ? ELSE assigned_to END,
                assigned_at = CASE WHEN ? = 1 THEN COALESCE(assigned_at, CURRENT_TIMESTAMP) ELSE assigned_at END
            WHERE id = ?
        """
        approved_int = 1 if approved else 0
        success = self.db.execute_query(query, (status, note, guard_user_id, status, approved_int, guard_user_id, approved_int, alert_id))
        if not success:
            return False, '[ERROR] Verification update failed'

        action = 'verified' if approved else 'rejected'
        self.log_alert_action(alert_id, action, f'Security {guard_user_id}: {note or "No note"}')

        if approved:
            return True, '[OK] Alert verified by community security'
        return True, '[OK] Alert rejected and marked as false alarm'

    def escalate_to_government(self, alert_id: int, note: str = '') -> tuple[bool, str]:
        """Escalate verified alert to government security service."""
        alert = self.get_alert_by_id(alert_id)
        if not alert:
            return False, '[ERROR] Alert not found'

        if (alert.verification_status or '').lower() != 'verified':
            return False, '[ERROR] Only verified alerts can be escalated'

        query = """
            UPDATE alerts
            SET escalated_to_government = 1,
                escalated_at = CURRENT_TIMESTAMP,
                verification_note = CASE
                    WHEN verification_note IS NULL OR verification_note = '' THEN ?
                    ELSE verification_note || ' | ' || ?
                END,
                status = 'active'
            WHERE id = ?
        """
        success = self.db.execute_query(query, (note, note, alert_id))
        if not success:
            return False, '[ERROR] Failed to escalate alert'

        return True, '[OK] Alert escalated to government security'

    def claim_alert(self, alert_id: int, responder_id: int) -> tuple[bool, str]:
        """Claim an alert for active handling by a security responder."""
        row = self.db.fetch_one('SELECT assigned_to, status FROM alerts WHERE id = ?', (alert_id,))
        if not row:
            return False, '✗ Alert not found'

        assigned_to, status = row
        if (status or '').lower() in {'resolved', 'rejected', 'false_alarm'}:
            return False, '✗ Closed alerts cannot be claimed'

        if assigned_to and int(assigned_to) != int(responder_id):
            return False, f'✗ Alert is already claimed by responder #{assigned_to}'

        success = self.db.execute_query(
            """
            UPDATE alerts
            SET assigned_to = ?,
                assigned_at = COALESCE(assigned_at, CURRENT_TIMESTAMP),
                status = CASE WHEN LOWER(status) = 'pending' THEN 'investigating' ELSE status END
            WHERE id = ?
            """,
            (responder_id, alert_id),
        )
        if not success:
            return False, '✗ Failed to claim alert'

        self.log_alert_action(alert_id, 'claimed', f'Responder {responder_id} claimed incident')
        return True, '✓ Alert claimed successfully'

    def release_alert(self, alert_id: int, responder_id: int) -> tuple[bool, str]:
        """Release a previously claimed alert."""
        row = self.db.fetch_one('SELECT assigned_to FROM alerts WHERE id = ?', (alert_id,))
        if not row:
            return False, '✗ Alert not found'

        assigned_to = row[0]
        if not assigned_to:
            return False, '✗ Alert is not assigned'

        if int(assigned_to) != int(responder_id):
            return False, f'✗ Alert is assigned to responder #{assigned_to}, not #{responder_id}'

        success = self.db.execute_query(
            """
            UPDATE alerts
            SET assigned_to = NULL,
                assigned_at = NULL,
                status = CASE WHEN LOWER(status) = 'investigating' THEN 'verified' ELSE status END
            WHERE id = ?
            """,
            (alert_id,),
        )
        if not success:
            return False, '✗ Failed to release alert'

        self.log_alert_action(alert_id, 'released', f'Responder {responder_id} released incident')
        return True, '✓ Alert released successfully'

    def bulk_resolve(self, alert_ids: List[int], resolver_id: int, note: str = '') -> tuple[int, int]:
        """Bulk resolve a list of alerts for high-volume operations."""
        resolved = 0
        failed = 0
        for alert_id in alert_ids:
            success = self.db.execute_query(
                """
                UPDATE alerts
                SET status = 'resolved',
                    resolved_at = CURRENT_TIMESTAMP,
                    resolved_by = ?,
                    verification_note = CASE
                        WHEN ? = '' THEN verification_note
                        WHEN verification_note IS NULL OR verification_note = '' THEN ?
                        ELSE verification_note || ' | ' || ?
                    END
                WHERE id = ?
                """,
                (resolver_id, note, note, note, alert_id),
            )
            if success:
                resolved += 1
                self.log_alert_action(alert_id, 'bulk_resolved', f'Resolver {resolver_id}: {note or "No note"}')
            else:
                failed += 1
        return resolved, failed

    def get_priority_queue(self, limit: int = 25, unassigned_only: bool = False) -> list[dict]:
        """Get priority-ranked queue for rapid responder action."""
        safe_limit = max(1, min(limit, 200))
        where_extra = ' AND assigned_to IS NULL' if unassigned_only else ''
        rows = self.db.fetch_all(
            f"""
            SELECT
                id,
                incident_type,
                location,
                severity,
                status,
                assigned_to,
                assigned_at,
                COALESCE(created_at, timestamp) AS created_time,
                CAST((strftime('%s', 'now') - strftime('%s', COALESCE(created_at, timestamp))) / 60 AS INTEGER) AS age_minutes
            FROM alerts
            WHERE LOWER(status) IN ('pending', 'verified', 'active', 'investigating')
            {self._non_demo_filter_clause()}
            {where_extra}
            ORDER BY
                CASE LOWER(COALESCE(severity, 'medium'))
                    WHEN 'critical' THEN 4
                    WHEN 'high' THEN 3
                    WHEN 'medium' THEN 2
                    ELSE 1
                END DESC,
                age_minutes DESC,
                COALESCE(created_at, timestamp) DESC
            LIMIT ?
            """,
            (safe_limit,),
        )

        result = []
        for row in rows:
            sev_rank = self._severity_rank(row[3])
            age_minutes = int(row[8] or 0)
            priority_score = sev_rank * 100 + min(age_minutes, 120)
            result.append(
                {
                    'id': row[0],
                    'incident_type': row[1],
                    'location': row[2],
                    'severity': (row[3] or 'medium').lower(),
                    'status': row[4],
                    'assigned_to': row[5],
                    'assigned_at': row[6],
                    'created_at': row[7],
                    'age_minutes': age_minutes,
                    'priority_score': priority_score,
                }
            )
        return result

    def get_assignment_summary(self) -> dict:
        """Assignment KPIs for command-and-control operations."""
        totals = self.db.fetch_one(
            """
            SELECT
                SUM(CASE WHEN assigned_to IS NOT NULL AND LOWER(status) IN ('pending', 'verified', 'active', 'investigating') THEN 1 ELSE 0 END) AS assigned_open,
                SUM(CASE WHEN assigned_to IS NULL AND LOWER(status) IN ('pending', 'verified', 'active', 'investigating') THEN 1 ELSE 0 END) AS unassigned_open,
                SUM(CASE WHEN LOWER(status) = 'resolved' THEN 1 ELSE 0 END) AS resolved_total
            FROM alerts
            WHERE 1=1
            """ + self._non_demo_filter_clause() + """
            """
        )
        values = totals or (0, 0, 0)
        return {
            'assigned_open': int(values[0] or 0),
            'unassigned_open': int(values[1] or 0),
            'resolved_total': int(values[2] or 0),
        }

    def deploy_response(
        self,
        alert_id: int,
        deployed_by: int,
        agency_role: str,
        police_units: int = 0,
        security_agents: int = 0,
        note: str = '',
    ) -> tuple[bool, str]:
        """Deploy police/security agents after report verification."""
        alert = self.get_alert_by_id(alert_id)
        if not alert:
            return False, '✗ Alert not found'

        normalized_role = (agency_role or '').strip().lower()
        if normalized_role not in {'community_security', 'government_security'}:
            return False, '✗ Only community or government security can deploy response'

        db_role = self._get_user_role(deployed_by)
        if db_role not in {'community_security', 'government_security'}:
            return False, '✗ Deployment user must be an authorized security officer'

        if (alert.verification_status or '').lower() != 'verified':
            return False, '✗ Alert must be verified before deployment'

        police = max(0, int(police_units or 0))
        security = max(0, int(security_agents or 0))
        if police == 0 and security == 0:
            return False, '✗ Specify at least one police unit or security agent'
        
        # Validate alert and user exist
        alert_check = self.db.fetch_one("SELECT id FROM alerts WHERE id = ?", (alert_id,))
        if not alert_check:
            return False, f'✗ Alert #{alert_id} not found'
        
        user_check = self.db.fetch_one("SELECT id FROM users WHERE id = ?", (deployed_by,))
        if not user_check:
            return False, f'✗ User #{deployed_by} not found'

        success = self.db.execute_query(
            """
            INSERT INTO alert_deployments
            (alert_id, deployed_by, agency_role, police_units, security_agents, deployment_note)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (alert_id, deployed_by, agency_role, police, security, note),
        )
        if not success:
            return False, '✗ Failed to save deployment action'

        self.db.execute_query(
            """
            UPDATE alerts
            SET status = CASE
                WHEN LOWER(status) IN ('verified', 'active') THEN 'investigating'
                ELSE status
            END
            WHERE id = ?
            """,
            (alert_id,),
        )

        self.log_alert_action(
            alert_id,
            'deployment',
            f'Deployed by {agency_role} user {deployed_by}: police={police}, security={security}, note={note or "n/a"}',
        )
        return True, '✓ Police/security deployment recorded successfully'

    def get_deployments(self, alert_id: int) -> List[dict]:
        """Get deployment history for one incident."""
        rows = self.db.fetch_all(
            """
            SELECT id, deployed_by, agency_role, police_units, security_agents, deployment_note, deployed_at
            FROM alert_deployments
            WHERE alert_id = ?
            ORDER BY deployed_at DESC
            """,
            (alert_id,),
        )
        return [
            {
                'id': row[0],
                'deployed_by': row[1],
                'agency_role': row[2],
                'police_units': row[3],
                'security_agents': row[4],
                'deployment_note': row[5],
                'deployed_at': row[6],
            }
            for row in rows
        ]

    def update_alert_status(self, alert_id: int, status: str) -> tuple[bool, str]:
        valid_statuses = ['pending', 'verified', 'rejected', 'active', 'resolved', 'investigating', 'false_alarm']
        if status not in valid_statuses:
            return False, f"✗ Invalid status. Must be one of: {', '.join(valid_statuses)}"

        success = self.db.execute_query('UPDATE alerts SET status = ? WHERE id = ?', (status, alert_id))
        if success:
            self.log_alert_action(alert_id, 'status_update', f'Status set to {status}')
        return (True, '✓ Alert status updated') if success else (False, '✗ Update failed')

    def log_alert_action(self, alert_id: int, action: str, details: str = '') -> bool:
        """Write audit events to alert_logs table."""
        # Validate alert exists before logging
        alert_exists = self.db.fetch_one("SELECT id FROM alerts WHERE id = ?", (alert_id,))
        if not alert_exists:
            print(f"✗ Alert #{alert_id} not found - action logging failed")
            return False
        
        return self.db.execute_query(
            """
            INSERT INTO alert_logs (alert_id, action, details)
            VALUES (?, ?, ?)
            """,
            (alert_id, action, details),
        )

    def auto_escalate_unverified(self, max_pending_minutes: int = 15) -> int:
        """Escalate severity for pending alerts that stay unverified too long."""
        stale_alerts = self.db.fetch_all(
            """
            SELECT id, severity
            FROM alerts
            WHERE (LOWER(status) = 'pending' OR LOWER(verification_status) = 'pending')
              AND datetime(COALESCE(created_at, timestamp)) <= datetime('now', '-' || ? || ' minutes')
            """,
            (max_pending_minutes,),
        )

        order = ['low', 'medium', 'high', 'critical']
        updated = 0
        for alert_id, severity in stale_alerts:
            current = (severity or 'medium').lower()
            if current not in order:
                current = 'medium'
            if current == 'critical':
                continue

            next_severity = order[min(order.index(current) + 1, len(order) - 1)]
            success = self.db.execute_query('UPDATE alerts SET severity = ? WHERE id = ?', (next_severity, alert_id))
            if success:
                updated += 1
                self.log_alert_action(
                    alert_id,
                    'auto_escalated',
                    f'Auto escalation due to pending verification timeout: {current} -> {next_severity}',
                )

        return updated

    def delete_alert(self, alert_id: int) -> tuple[bool, str]:
        """Safely delete an alert and all its related records (cascade delete)."""
        try:
            # Verify alert exists
            alert = self.get_alert_by_id(alert_id)
            if not alert:
                return False, f'✗ Alert #{alert_id} not found'

            # Log deletion BEFORE deleting (FK constraint requires alert to still exist for logging)
            self.log_alert_action(alert_id, 'deleted', f'Alert #{alert_id} permanently deleted from system')

            # Delete all related records in cascade order (respecting FK constraints)
            # 1. Delete notifications for this alert
            self.db.execute_query('DELETE FROM notifications WHERE alert_id = ?', (alert_id,))

            # 2. Delete alert documents
            self.db.execute_query('DELETE FROM alert_documents WHERE alert_id = ?', (alert_id,))

            # 3. Delete alert deployments
            self.db.execute_query('DELETE FROM alert_deployments WHERE alert_id = ?', (alert_id,))

            # 4. Delete alarm logs
            self.db.execute_query('DELETE FROM alarm_logs WHERE alert_id = ?', (alert_id,))

            # 5. Clear alarm_control if it references this alert
            self.db.execute_query('UPDATE alarm_control SET alert_id = NULL WHERE alert_id = ?', (alert_id,))

            # 6. Delete alert logs (audit trail) - do this last since log references alerts via FK
            self.db.execute_query('DELETE FROM alert_logs WHERE alert_id = ?', (alert_id,))

            # 7. Finally delete the alert itself
            success = self.db.execute_query('DELETE FROM alerts WHERE id = ?', (alert_id,))

            if not success:
                return False, f'✗ Failed to delete alert #{alert_id} from database'

            return True, f'✓ Alert #{alert_id} and all related records successfully deleted'
        except Exception as e:
            return False, f'✗ Deletion error: {str(e)}'

    def update_alert(
        self,
        alert_id: int,
        incident_type: str,
        description: str,
        location: str,
        severity: str,
        status: str,
        verification_note: str = '',
    ) -> tuple[bool, str]:
        """Admin/security update endpoint for report edit/modify workflows."""
        alert = self.get_alert_by_id(alert_id)
        if not alert:
            return False, '✗ Alert not found'

        clean_type = (incident_type or '').strip()
        clean_desc = (description or '').strip()
        clean_location = (location or '').strip()
        clean_severity = (severity or '').strip().lower()
        clean_status = (status or '').strip().lower()
        clean_note = (verification_note or '').strip()

        if len(clean_type) < 2:
            return False, '✗ Incident type must be at least 2 characters'
        if len(clean_desc) < 5:
            return False, '✗ Description must be at least 5 characters'
        if len(clean_location) < 2:
            return False, '✗ Location must be at least 2 characters'
        if clean_severity not in {'low', 'medium', 'high', 'critical'}:
            return False, '✗ Severity must be one of: low, medium, high, critical'
        if clean_status not in {'pending', 'verified', 'rejected', 'active', 'resolved', 'investigating', 'false_alarm'}:
            return False, '✗ Invalid status value'

        success = self.db.execute_query(
            """
            UPDATE alerts
            SET incident_type = ?,
                description = ?,
                location = ?,
                severity = ?,
                status = ?,
                verification_note = ?
            WHERE id = ?
            """,
            (
                clean_type,
                clean_desc,
                clean_location,
                clean_severity,
                clean_status,
                clean_note,
                alert_id,
            ),
        )
        if not success:
            return False, '✗ Failed to update alert'

        self.log_alert_action(alert_id, 'modified', f'Alert modified by admin/security interface')
        return True, '✓ Alert updated successfully'

    def get_alert_count(self) -> int:
        result = self.db.fetch_one(
            f"SELECT COUNT(*) FROM alerts WHERE LOWER(status) IN ('pending', 'verified', 'active', 'investigating') {self._non_demo_filter_clause()}"
        )
        return result[0] if result else 0

    def get_total_reported_count(self) -> int:
        """Fast total incident count for dashboard cards."""
        result = self.db.fetch_one(f"SELECT COUNT(*) FROM alerts WHERE 1=1 {self._non_demo_filter_clause()}")
        return int(result[0]) if result else 0

    def get_pending_verification_count(self) -> int:
        """Fast pending-verification count without loading full alert rows."""
        result = self.db.fetch_one(
            """
            SELECT COUNT(*)
            FROM alerts
                WHERE (LOWER(COALESCE(status, 'pending')) = 'pending'
                    OR LOWER(COALESCE(verification_status, 'pending')) = 'pending')
                """ + self._non_demo_filter_clause() + """
            """
        )
        return int(result[0]) if result else 0

    def get_escalated_alert_count(self) -> int:
        """Fast escalated-alert count without loading full alert rows."""
        result = self.db.fetch_one(
            f"SELECT COUNT(*) FROM alerts WHERE escalated_to_government = 1 {self._non_demo_filter_clause()}"
        )
        return int(result[0]) if result else 0

    def get_response_time_seconds(self, alert_id: int) -> Optional[float]:
        """Return response time between report and verification in seconds."""
        row = self.db.fetch_one(
            """
            SELECT
                (strftime('%s', COALESCE(verified_at, CURRENT_TIMESTAMP)) - strftime('%s', COALESCE(created_at, timestamp)))
            FROM alerts
            WHERE id = ?
            """,
            (alert_id,),
        )
        if not row or row[0] is None:
            return None
        return float(row[0])

    def get_most_common_incident_type(self) -> Optional[str]:
        query = """
            SELECT incident_type, COUNT(*) as count
            FROM alerts
            WHERE 1=1
        """ + self._non_demo_filter_clause() + """
            GROUP BY incident_type
            ORDER BY count DESC
            LIMIT 1
        """
        result = self.db.fetch_one(query)
        return result[0] if result else None

    def get_nearby_alerts(self, latitude: float, longitude: float, radius_km: float = 5) -> List[Alert]:
        lat_delta = radius_km / 111.0
        lon_delta = radius_km / (111.0 * abs(__import__('math').cos(__import__('math').radians(latitude))))

        query = self._select_base_query() + """
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
              AND latitude BETWEEN ? AND ?
              AND longitude BETWEEN ? AND ?
                """ + self._non_demo_filter_clause() + """
            ORDER BY timestamp DESC
        """
        rows = self.db.fetch_all(
            query,
            (
                latitude - lat_delta,
                latitude + lat_delta,
                longitude - lon_delta,
                longitude + lon_delta,
            ),
        )
        return [self._row_to_alert(row) for row in rows]

    def get_operations_metrics(self) -> dict:
        """Operational metrics used by NOC/admin dashboards."""
        totals = self.db.fetch_one(
            """
            SELECT
                COUNT(*) AS total_reports,
                SUM(CASE WHEN LOWER(status) = 'pending' OR LOWER(verification_status) = 'pending' THEN 1 ELSE 0 END) AS pending_reports,
                SUM(CASE WHEN LOWER(status) = 'verified' THEN 1 ELSE 0 END) AS verified_reports,
                SUM(CASE WHEN LOWER(status) = 'resolved' THEN 1 ELSE 0 END) AS resolved_reports,
                SUM(CASE WHEN escalated_to_government = 1 THEN 1 ELSE 0 END) AS escalated_reports
            FROM alerts
            WHERE 1=1
            """ + self._non_demo_filter_clause() + """
            """
        )
        severity_rows = self.db.fetch_all(
            """
            SELECT LOWER(COALESCE(severity, 'medium')) AS severity, COUNT(*)
            FROM alerts
            WHERE 1=1
            """ + self._non_demo_filter_clause() + """
            GROUP BY LOWER(COALESCE(severity, 'medium'))
            """
        )

        avg_response_row = self.db.fetch_one(
            """
            SELECT AVG(strftime('%s', verified_at) - strftime('%s', COALESCE(created_at, timestamp)))
            FROM alerts
            WHERE verified_at IS NOT NULL
            """ + self._non_demo_filter_clause() + """
            """
        )

        counts = totals or (0, 0, 0, 0, 0)
        return {
            'total_reports': int(counts[0] or 0),
            'pending_reports': int(counts[1] or 0),
            'verified_reports': int(counts[2] or 0),
            'resolved_reports': int(counts[3] or 0),
            'escalated_reports': int(counts[4] or 0),
            'avg_verification_seconds': float(avg_response_row[0]) if avg_response_row and avg_response_row[0] is not None else None,
            'severity_distribution': {level: qty for level, qty in severity_rows},
        }

    def get_hotspots(self, limit: int = 10, hours: int = 48) -> list[dict]:
        """Return top hotspot locations for decision-making and live ops displays."""
        safe_limit = max(1, min(limit, 50))
        safe_hours = max(1, min(hours, 24 * 14))
        rows = self.db.fetch_all(
            """
            SELECT
                location,
                COUNT(*) AS reports,
                SUM(CASE WHEN LOWER(COALESCE(severity, 'medium')) IN ('high', 'critical') THEN 1 ELSE 0 END) AS severe_reports,
                MAX(COALESCE(created_at, timestamp)) AS last_seen
            FROM alerts
            WHERE datetime(COALESCE(created_at, timestamp)) > datetime('now', '-' || ? || ' hours')
            """ + self._non_demo_filter_clause() + """
            GROUP BY location
            ORDER BY severe_reports DESC, reports DESC, last_seen DESC
            LIMIT ?
            """,
            (safe_hours, safe_limit),
        )
        return [
            {
                'location': row[0],
                'reports': int(row[1] or 0),
                'severe_reports': int(row[2] or 0),
                'last_seen': row[3],
            }
            for row in rows
        ]

    def get_top_incident_types(self, limit: int = 8, hours: int = 168) -> list[dict]:
        """Return top incident categories for trend monitoring."""
        safe_limit = max(1, min(limit, 30))
        safe_hours = max(1, min(hours, 24 * 30))
        rows = self.db.fetch_all(
            """
            SELECT incident_type, COUNT(*) AS reports
            FROM alerts
            WHERE datetime(COALESCE(created_at, timestamp)) > datetime('now', '-' || ? || ' hours')
            """ + self._non_demo_filter_clause() + """
            GROUP BY incident_type
            ORDER BY reports DESC
            LIMIT ?
            """,
            (safe_hours, safe_limit),
        )
        return [{'incident_type': row[0], 'reports': int(row[1] or 0)} for row in rows]
