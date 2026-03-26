"""
Background Tasks Service
Real-time alert monitoring and periodic task processing
"""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime, timedelta
from typing import Callable, Optional, Dict
import logging
from database import DatabaseManager
from notification_engine import NotificationEngine
from communication_service import CommunicationService


class BackgroundTasksService:
    """Service for managing background tasks and scheduled jobs"""
    
    def __init__(self, db_manager: DatabaseManager,
                 notification_engine: NotificationEngine,
                 communication_service: CommunicationService):
        """
        Initialize background tasks service
        
        Args:
            db_manager: DatabaseManager instance
            notification_engine: NotificationEngine instance
            communication_service: CommunicationService instance
        """
        
        self.db = db_manager
        self.notification_engine = notification_engine
        self.communication_service = communication_service
        
        self.scheduler = BackgroundScheduler()
        self.logger = logging.getLogger('background_tasks')
        
        self._last_processed_alert_id = 0
        self._is_running = False
    
    def start(self):
        """Start the background task scheduler"""
        
        if self._is_running:
            self.logger.warning("Scheduler already running")
            return
        
        # Add scheduled tasks
        self._add_alert_check_task()
        self._add_notification_cleanup_task()
        self._add_system_health_task()
        self._add_daily_report_task()
        
        # Start scheduler
        self.scheduler.start()
        self._is_running = True
        self.logger.info("Background tasks scheduler started")
    
    def stop(self):
        """Stop the background task scheduler"""
        
        if not self._is_running:
            return
        
        self.scheduler.shutdown()
        self._is_running = False
        self.logger.info("Background tasks scheduler stopped")
    
    def _add_alert_check_task(self):
        """Add task to check for new alerts every 2 minutes"""
        
        self.scheduler.add_job(
            func=self._check_new_alerts,
            trigger=IntervalTrigger(minutes=2),
            id='check_new_alerts',
            name='Check for new alerts',
            replace_existing=True
        )
    
    def _add_notification_cleanup_task(self):
        """Add task to clean up old notifications every 6 hours"""
        
        self.scheduler.add_job(
            func=self._cleanup_old_notifications,
            trigger=IntervalTrigger(hours=6),
            id='cleanup_notifications',
            name='Clean up old notifications',
            replace_existing=True
        )
    
    def _add_system_health_task(self):
        """Add task to check system health every 30 minutes"""
        
        self.scheduler.add_job(
            func=self._check_system_health,
            trigger=IntervalTrigger(minutes=30),
            id='system_health',
            name='System health check',
            replace_existing=True
        )
    
    def _add_daily_report_task(self):
        """Add task to generate daily report at 12:00 AM"""
        
        self.scheduler.add_job(
            func=self._generate_daily_report,
            trigger=IntervalTrigger(hours=24),
            id='daily_report',
            name='Generate daily report',
            replace_existing=True
        )
    
    def _check_new_alerts(self):
        """Background task: Check for new alerts and trigger notifications"""
        
        try:
            self.logger.info(f"Checking for new alerts (last ID: {self._last_processed_alert_id})")
            
            # Get alerts newer than last processed
            query = """
                SELECT id, user_id, incident_type, description, location, 
                       latitude, longitude, severity, timestamp, status
                FROM alerts
                WHERE id > ?
                ORDER BY id ASC
            """
            
            results = self.db.fetch_all(query, (self._last_processed_alert_id,))
            
            if not results:
                self.logger.debug("No new alerts found")
                return
            
            self.logger.info(f"Found {len(results)} new alert(s)")
            
            # Process each new alert
            for result in results:
                alert_id = result[0]
                
                # Get full alert details
                alert_data = {
                    'id': result[0],
                    'user_id': result[1],
                    'incident_type': result[2],
                    'description': result[3],
                    'location': result[4],
                    'latitude': result[5],
                    'longitude': result[6],
                    'severity': result[7],
                    'timestamp': result[8],
                    'status': result[9]
                }
                
                # Get user info
                user_query = "SELECT id, email, phone, location FROM users WHERE id = ?"
                user_result = self.db.fetch_one(user_query, (result[1],))
                
                if user_result:
                    user_data = {
                        'id': user_result[0],
                        'email': user_result[1],
                        'phone': user_result[2],
                        'location': user_result[3]
                    }
                    
                    # Process alert through notification engine
                    try:
                        notification_result = self.notification_engine.process_alert_background(
                            alert=alert_data,
                            user=user_data
                        )
                        
                        self.logger.info(f"Alert {alert_id} processed: {notification_result}")
                    except Exception as e:
                        self.logger.error(f"Error processing alert {alert_id}: {str(e)}")
                
                # Update last processed alert
                self._last_processed_alert_id = alert_id
        
        except Exception as e:
            self.logger.error(f"Error in alert check task: {str(e)}")
    
    def _cleanup_old_notifications(self):
        """Background task: Remove notifications older than 30 days"""
        
        try:
            self.logger.info("Running notification cleanup task")
            
            cutoff_date = datetime.now() - timedelta(days=30)
            
            query = """
                DELETE FROM notifications
                WHERE created_at < ?
            """
            
            import sqlite3
            self.db.execute_query(query, (cutoff_date.isoformat(),))
            
            self.logger.info(f"Deleted notifications older than {cutoff_date}")
        
        except Exception as e:
            self.logger.error(f"Error in cleanup task: {str(e)}")
    
    def _check_system_health(self):
        """Background task: Check system health and log metrics"""
        
        try:
            self.logger.info("Running system health check")
            
            health_data = {
                'timestamp': datetime.now().isoformat(),
                'database_accessible': False,
                'total_users': 0,
                'total_alerts': 0,
                'pending_notifications': 0,
                'unread_notifications': 0,
                'avg_response_time_ms': 0
            }
            
            # Check database connectivity
            try:
                count_query = "SELECT COUNT(*) FROM users"
                result = self.db.fetch_one(count_query)
                if result:
                    health_data['database_accessible'] = True
                    health_data['total_users'] = result[0]
            except:
                pass
            
            # Count alerts
            try:
                count_query = "SELECT COUNT(*) FROM alerts"
                result = self.db.fetch_one(count_query)
                if result:
                    health_data['total_alerts'] = result[0]
            except:
                pass
            
            # Count pending notifications
            try:
                count_query = "SELECT COUNT(*) FROM notifications WHERE status = 'unread'"
                result = self.db.fetch_one(count_query)
                if result:
                    health_data['unread_notifications'] = result[0]
            except:
                pass
            
            self.logger.info(f"System health: {health_data}")
            
            # Store health check in database
            self._log_health_check(health_data)
        
        except Exception as e:
            self.logger.error(f"Error in health check task: {str(e)}")
    
    def _generate_daily_report(self):
        """Background task: Generate and store daily alert report"""
        
        try:
            self.logger.info("Generating daily alert report")
            
            yesterday = datetime.now() - timedelta(days=1)
            
            report_data = {
                'date': yesterday.strftime('%Y-%m-%d'),
                'generated_at': datetime.now().isoformat(),
                'alerts_created': 0,
                'critical_alerts': 0,
                'high_alerts': 0,
                'notifications_sent': 0,
                'top_incident_type': None,
                'top_location': None
            }
            
            # Count alerts created today
            query = """
                SELECT COUNT(*) FROM alerts
                WHERE DATE(timestamp) = DATE(?)
            """
            result = self.db.fetch_one(query, (yesterday.isoformat(),))
            if result:
                report_data['alerts_created'] = result[0]
            
            # Count critical alerts
            query = """
                SELECT COUNT(*) FROM alerts
                WHERE DATE(timestamp) = DATE(?) AND severity = 'critical'
            """
            result = self.db.fetch_one(query, (yesterday.isoformat(),))
            if result:
                report_data['critical_alerts'] = result[0]
            
            # Count high severity alerts
            query = """
                SELECT COUNT(*) FROM alerts
                WHERE DATE(timestamp) = DATE(?) AND severity = 'high'
            """
            result = self.db.fetch_one(query, (yesterday.isoformat(),))
            if result:
                report_data['high_alerts'] = result[0]
            
            # Get top incident type
            query = """
                SELECT incident_type, COUNT(*) as count
                FROM alerts
                WHERE DATE(timestamp) = DATE(?)
                GROUP BY incident_type
                ORDER BY count DESC
                LIMIT 1
            """
            result = self.db.fetch_one(query, (yesterday.isoformat(),))
            if result:
                report_data['top_incident_type'] = result[0]
            
            # Get top location
            query = """
                SELECT location, COUNT(*) as count
                FROM alerts
                WHERE DATE(timestamp) = DATE(?)
                GROUP BY location
                ORDER BY count DESC
                LIMIT 1
            """
            result = self.db.fetch_one(query, (yesterday.isoformat(),))
            if result:
                report_data['top_location'] = result[0]
            
            self.logger.info(f"Daily report generated: {report_data}")
            
            # Store report in database
            self._store_daily_report(report_data)
        
        except Exception as e:
            self.logger.error(f"Error generating daily report: {str(e)}")
    
    def _log_health_check(self, health_data: Dict):
        """Log health check data to database"""
        
        try:
            query = """
                CREATE TABLE IF NOT EXISTS health_checks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP,
                    database_accessible BOOLEAN,
                    total_users INTEGER,
                    total_alerts INTEGER,
                    pending_notifications INTEGER,
                    unread_notifications INTEGER,
                    avg_response_time_ms REAL
                )
            """
            
            self.db.execute_query(query)
            
            insert_query = """
                INSERT INTO health_checks 
                (timestamp, database_accessible, total_users, total_alerts, 
                 pending_notifications, unread_notifications, avg_response_time_ms)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            
            self.db.execute_query(insert_query, (
                health_data['timestamp'],
                health_data['database_accessible'],
                health_data['total_users'],
                health_data['total_alerts'],
                health_data['pending_notifications'],
                health_data['unread_notifications'],
                health_data['avg_response_time_ms']
            ))
        except Exception as e:
            self.logger.debug(f"Health check logging error: {str(e)}")
    
    def _store_daily_report(self, report_data: Dict):
        """Store daily report in database"""
        
        try:
            query = """
                CREATE TABLE IF NOT EXISTS daily_reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT UNIQUE,
                    generated_at TIMESTAMP,
                    alerts_created INTEGER,
                    critical_alerts INTEGER,
                    high_alerts INTEGER,
                    notifications_sent INTEGER,
                    top_incident_type TEXT,
                    top_location TEXT
                )
            """
            
            self.db.execute_query(query)
            
            insert_query = """
                INSERT OR REPLACE INTO daily_reports
                (date, generated_at, alerts_created, critical_alerts, high_alerts,
                 notifications_sent, top_incident_type, top_location)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            self.db.execute_query(insert_query, (
                report_data['date'],
                report_data['generated_at'],
                report_data['alerts_created'],
                report_data['critical_alerts'],
                report_data['high_alerts'],
                report_data['notifications_sent'],
                report_data['top_incident_type'],
                report_data['top_location']
            ))
        except Exception as e:
            self.logger.debug(f"Report storage error: {str(e)}")
    
    def add_custom_job(self, job_id: str, func: Callable,
                      interval_minutes: int = 5,
                      job_name: str = None) -> bool:
        """
        Add a custom background job
        
        Args:
            job_id: Unique job identifier
            func: Function to execute
            interval_minutes: Interval in minutes
            job_name: Display name for job
            
        Returns:
            True if added successfully
        """
        
        try:
            self.scheduler.add_job(
                func=func,
                trigger=IntervalTrigger(minutes=interval_minutes),
                id=job_id,
                name=job_name or job_id,
                replace_existing=True
            )
            self.logger.info(f"Custom job '{job_id}' added")
            return True
        except Exception as e:
            self.logger.error(f"Error adding custom job: {str(e)}")
            return False
    
    def remove_job(self, job_id: str) -> bool:
        """Remove a scheduled job"""
        
        try:
            self.scheduler.remove_job(job_id)
            self.logger.info(f"Job '{job_id}' removed")
            return True
        except Exception as e:
            self.logger.error(f"Error removing job: {str(e)}")
            return False
    
    def get_jobs(self) -> Dict:
        """Get list of all scheduled jobs"""
        
        jobs_list = []
        for job in self.scheduler.get_jobs():
            jobs_list.append({
                'id': job.id,
                'name': job.name,
                'next_run_time': str(job.next_run_time) if job.next_run_time else None
            })
        
        return {
            'is_running': self._is_running,
            'total_jobs': len(jobs_list),
            'jobs': jobs_list
        }
