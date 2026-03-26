"""
Database Connection and Initialization Module
Handles SQLite database creation and connection management
"""

import sqlite3
import threading
from typing import Any, List, Optional, Sequence, Tuple

class DatabaseManager:
    """Manages SQLite database connections and operations"""
    
    def __init__(self, db_name: str = "emergency_alerts.db"):
        """
        Initialize database connection
        
        Args:
            db_name: Name of the SQLite database file
        """
        self.db_name = db_name
        self.connection = None
        self.cursor = None
        self._db_lock = threading.RLock()
        self.init_database()
    
    def init_database(self):
        """Create database connection and initialize tables"""
        try:
            self.connection = sqlite3.connect(self.db_name, check_same_thread=False, timeout=15.0)
            self.cursor = self.connection.cursor()
            self._configure_sqlite_for_scale()
            self.create_tables()
            print(f"[OK] Database '{self.db_name}' initialized successfully")
        except sqlite3.Error as e:
            print(f"[ERROR] Database initialization error: {e}")
            raise

    def _configure_sqlite_for_scale(self):
        """Tune SQLite pragmas for concurrent desktop/API workloads."""
        with self._db_lock:
            self.cursor.execute('PRAGMA foreign_keys = ON')
            self.cursor.execute('PRAGMA journal_mode = WAL')
            self.cursor.execute('PRAGMA synchronous = NORMAL')
            self.cursor.execute('PRAGMA temp_store = MEMORY')
            self.cursor.execute('PRAGMA cache_size = -64000')
            self.cursor.execute('PRAGMA busy_timeout = 5000')
    
    def create_tables(self):
        """Create all required tables if they don't exist"""
        with self._db_lock:
            # Users table
            self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                phone TEXT NOT NULL,
                location TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'citizen',
                theme_preference TEXT DEFAULT 'light',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_admin INTEGER DEFAULT 0
            )
            ''')
        
        # Alerts table (incidents)
            self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                incident_type TEXT NOT NULL,
                description TEXT NOT NULL,
                location TEXT NOT NULL,
                street_address TEXT,
                zip_code TEXT,
                latitude REAL,
                longitude REAL,
                photo_path TEXT,
                severity TEXT DEFAULT 'medium',
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'active',
                verification_status TEXT DEFAULT 'pending',
                verification_note TEXT,
                verified_by INTEGER,
                verified_at TIMESTAMP,
                escalated_to_government INTEGER DEFAULT 0,
                escalated_at TIMESTAMP,
                assigned_to INTEGER,
                assigned_at TIMESTAMP,
                resolved_by INTEGER,
                resolved_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            ''')
        
        # Notifications table
            self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_read INTEGER DEFAULT 0,
                FOREIGN KEY (alert_id) REFERENCES alerts(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            ''')
        
        # Alert history/logs table
            self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS alert_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                details TEXT,
                FOREIGN KEY (alert_id) REFERENCES alerts(id)
            )
            ''')

            # Citizen identity and evidence documents attached to reports.
            self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS alert_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_id INTEGER NOT NULL,
                document_type TEXT NOT NULL,
                file_path TEXT NOT NULL,
                uploaded_by INTEGER,
                verification_status TEXT DEFAULT 'pending',
                verified_by INTEGER,
                verified_at TIMESTAMP,
                verification_note TEXT,
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (alert_id) REFERENCES alerts(id),
                FOREIGN KEY (uploaded_by) REFERENCES users(id),
                FOREIGN KEY (verified_by) REFERENCES users(id)
            )
            ''')

            # Security deployment actions (police/security agents) for incident response.
            self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS alert_deployments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_id INTEGER NOT NULL,
                deployed_by INTEGER NOT NULL,
                agency_role TEXT NOT NULL,
                police_units INTEGER DEFAULT 0,
                security_agents INTEGER DEFAULT 0,
                deployment_note TEXT,
                deployed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (alert_id) REFERENCES alerts(id),
                FOREIGN KEY (deployed_by) REFERENCES users(id)
            )
            ''')

            # Alarm logs table for local/global trigger audit
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS alarm_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_id INTEGER NOT NULL,
                    triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    alarm_type TEXT NOT NULL,
                    severity TEXT,
                    details TEXT,
                    FOREIGN KEY (alert_id) REFERENCES alerts(id)
                )
            ''')

            # Global alarm control (single-row state shared by all app clients)
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS alarm_control (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    alarm_active INTEGER DEFAULT 0,
                    alert_id INTEGER,
                    severity TEXT DEFAULT 'critical',
                    source TEXT DEFAULT 'manual',
                    reason TEXT,
                    requested_by INTEGER,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    version INTEGER DEFAULT 0,
                    FOREIGN KEY (alert_id) REFERENCES alerts(id),
                    FOREIGN KEY (requested_by) REFERENCES users(id)
                )
            ''')
            self.cursor.execute(
                '''
                INSERT OR IGNORE INTO alarm_control
                (id, alarm_active, severity, source, reason, requested_by, version)
                VALUES (1, 0, 'critical', 'system', 'Initial alarm control row', NULL, 0)
                '''
            )
        
        # Statistics/analytics table
            self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS statistics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE DEFAULT CURRENT_DATE,
                total_alerts INTEGER DEFAULT 0,
                total_users INTEGER DEFAULT 0,
                most_common_incident TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            ''')

            # External device registry for broadcast simulation
            self.cursor.execute('''
                CREATE TABLE IF NOT EXISTS registered_devices (
                    device_id TEXT PRIMARY KEY,
                    device_type TEXT NOT NULL,
                    config TEXT NOT NULL,
                    is_active BOOLEAN DEFAULT 1,
                    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Lightweight migrations for existing databases
            self._ensure_column('users', 'role', "TEXT DEFAULT 'citizen'")
            self._ensure_column('users', 'theme_preference', "TEXT DEFAULT 'light'")
            self._ensure_column('alerts', 'photo_path', 'TEXT')
            self._ensure_column('alerts', 'created_at', 'TIMESTAMP')
            self._ensure_column('alerts', 'verification_status', "TEXT DEFAULT 'pending'")
            self._ensure_column('alerts', 'verification_note', 'TEXT')
            self._ensure_column('alerts', 'verified_by', 'INTEGER')
            self._ensure_column('alerts', 'verified_at', 'TIMESTAMP')
            self._ensure_column('alerts', 'escalated_to_government', 'INTEGER DEFAULT 0')
            self._ensure_column('alerts', 'escalated_at', 'TIMESTAMP')
            self._ensure_column('alerts', 'assigned_to', 'INTEGER')
            self._ensure_column('alerts', 'assigned_at', 'TIMESTAMP')
            self._ensure_column('alerts', 'resolved_by', 'INTEGER')
            self._ensure_column('alerts', 'resolved_at', 'TIMESTAMP')
            self._ensure_column('alerts', 'street_address', 'TEXT')
            self._ensure_column('alerts', 'zip_code', 'TEXT')

            # Performance indexes for high-volume workloads.
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_status_time ON alerts(status, timestamp DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_verify_status ON alerts(verification_status, created_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_escalated ON alerts(escalated_to_government, escalated_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_location_time ON alerts(location, created_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_user_time ON alerts(user_id, created_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_assigned_status ON alerts(assigned_to, status, created_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_notifications_user_read ON notifications(user_id, is_read, sent_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alert_logs_alert_time ON alert_logs(alert_id, timestamp DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alert_documents_alert_type ON alert_documents(alert_id, document_type, uploaded_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alert_deployments_alert_time ON alert_deployments(alert_id, deployed_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_created_time ON alerts(created_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_severity_status_time ON alerts(severity, verification_status, created_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_role_queue ON alerts(escalated_to_government, verification_status, status, created_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alert_documents_verification ON alert_documents(alert_id, verification_status, uploaded_at DESC)")
            self.cursor.execute("CREATE INDEX IF NOT EXISTS idx_alerts_zip_time ON alerts(zip_code, created_at DESC)")
            
            self.connection.commit()

    def _ensure_column(self, table_name: str, column_name: str, column_definition: str):
        """Add a column if it does not exist yet (safe migration helper)."""
        try:
            with self._db_lock:
                self.cursor.execute(f"PRAGMA table_info({table_name})")
                existing_columns = [row[1] for row in self.cursor.fetchall()]
                if column_name not in existing_columns:
                    self.cursor.execute(
                        f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}"
                    )
        except sqlite3.Error as e:
            print(f"[ERROR] Column migration error for {table_name}.{column_name}: {e}")
    
    @staticmethod
    def _to_query_params(params: Optional[Sequence[Any]]) -> Tuple[Any, ...]:
        """Normalize SQL parameters to an immutable tuple for sqlite bindings."""
        if params is None:
            return ()
        if isinstance(params, tuple):
            return params
        if isinstance(params, list):
            return tuple(params)
        return (params,)

    def execute_query(self, query: str, params: Optional[Sequence[Any]] = ()) -> bool:
        """
        Execute a single query (INSERT, UPDATE, DELETE)

        Args:
            query: SQL query string
            params: Query parameters

        Returns:
            True if successful, False otherwise
        """
        try:
            with self._db_lock:
                cursor = self.connection.cursor()
                cursor.execute(query, self._to_query_params(params))
                self.connection.commit()
            return True
        except sqlite3.Error as e:
            print(f"[ERROR] Query execution error: {e}")
            return False

    def execute_insert(self, query: str, params: Optional[Sequence[Any]] = ()) -> Optional[int]:
        """Execute INSERT and return row id atomically to avoid concurrent race conditions."""
        try:
            with self._db_lock:
                cursor = self.connection.cursor()
                cursor.execute(query, self._to_query_params(params))
                self.connection.commit()
                return cursor.lastrowid
        except sqlite3.Error as e:
            print(f"[ERROR] Insert execution error: {e}")
            return None

    def fetch_one(self, query: str, params: Optional[Sequence[Any]] = ()) -> Optional[Tuple]:
        """
        Fetch a single row

        Args:
            query: SQL query string
            params: Query parameters

        Returns:
            Single row tuple or None
        """
        try:
            with self._db_lock:
                cursor = self.connection.cursor()
                cursor.execute(query, self._to_query_params(params))
                return cursor.fetchone()
        except sqlite3.Error as e:
            print(f"[ERROR] Fetch error: {e}")
            return None

    def fetch_all(self, query: str, params: Optional[Sequence[Any]] = ()) -> List[Tuple]:
        """
        Fetch all rows

        Args:
            query: SQL query string
            params: Query parameters

        Returns:
            List of row tuples
        """
        try:
            with self._db_lock:
                cursor = self.connection.cursor()
                cursor.execute(query, self._to_query_params(params))
                return cursor.fetchall()
        except sqlite3.Error as e:
            print(f"[ERROR] Fetch error: {e}")
            return []
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            print("[OK] Database connection closed")
    
    def __del__(self):
        """Destructor to ensure connection is closed"""
        self.close()
