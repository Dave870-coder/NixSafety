"""
Notification Service
Handles alert notifications and messaging
"""

import json
from typing import Optional, List
from datetime import datetime
from database import DatabaseManager
from models import Notification

class NotificationService:
    """Service for notification-related operations"""
    
    def __init__(self, db_manager: DatabaseManager, log_file: str = "alerts.log"):
        """
        Initialize notification service
        
        Args:
            db_manager: DatabaseManager instance
            log_file: Path to log file for notifications
        """
        self.db = db_manager
        self.log_file = log_file
    
    def create_notification(self, alert_id: int, user_id: int, 
                           message: str) -> tuple[bool, str, Optional[int]]:
        """
        Create a notification for an alert
        
        Args:
            alert_id: Alert ID
            user_id: User receiving the notification
            message: Notification message
            
        Returns:
            Tuple of (success, message, notification_id)
        """
        # Validate message
        if not message or len(message.strip()) < 2:
            return False, "✗ Message required", None
        
        # Validate alert exists (FK check before insert)
        alert_exists = self.db.fetch_one("SELECT id FROM alerts WHERE id = ?", (alert_id,))
        if not alert_exists:
            return False, f"✗ Alert #{alert_id} not found", None
        
        # Validate user exists (FK check before insert)
        user_exists = self.db.fetch_one("SELECT id FROM users WHERE id = ?", (user_id,))
        if not user_exists:
            return False, f"✗ User #{user_id} not found", None
        
        query = """
            INSERT INTO notifications (alert_id, user_id, message)
            VALUES (?, ?, ?)
        """
        notif_id = self.db.execute_insert(query, (alert_id, user_id, message))

        if notif_id:
            # Log the notification
            self._log_notification(alert_id, user_id, message)

            return True, "✓ Notification created", notif_id
        return False, "✗ Failed to create notification", None
    
    def send_notifications_for_alert(self, alert_id: int, 
                                     alert_user_id: int,
                                     alert_message: str,
                                     exclude_user_id: bool = True) -> tuple[int, str]:
        """
        Send notifications to all users about an alert
        (using same location as alert reporter)
        
        Args:
            alert_id: Alert ID
            alert_user_id: User who reported the alert
            alert_message: Message content
            exclude_user_id: Whether to exclude the alert reporter
            
        Returns:
            Tuple of (notification_count, status_message)
        """
        # Get all users
        if exclude_user_id:
            query = "SELECT id, location FROM users WHERE id != ?"
            params = (alert_user_id,)
        else:
            query = "SELECT id, location FROM users"
            params = ()
        
        users = self.db.fetch_all(query, params)
        
        notif_count = 0
        for user in users:
            user_id = user[0]
            success, _, _ = self.create_notification(alert_id, user_id, alert_message)
            if success:
                notif_count += 1
        
        return notif_count, f"✓ Sent {notif_count} notifications"

    def send_notification_to_role(self, alert_id: int, role: str, message: str) -> tuple[int, str]:
        """Send notification to all users in a given role."""
        users = self.db.fetch_all("SELECT id FROM users WHERE role = ?", (role,))
        notif_count = 0
        for user in users:
            success, _, _ = self.create_notification(alert_id, user[0], message)
            if success:
                notif_count += 1
        return notif_count, f"✓ Sent {notif_count} notifications to {role}"
    
    def get_notification_by_id(self, notif_id: int) -> Optional[Notification]:
        """
        Get notification by ID
        
        Args:
            notif_id: Notification ID
            
        Returns:
            Notification object or None
        """
        query = """
            SELECT id, alert_id, user_id, message, sent_at, is_read
            FROM notifications WHERE id = ?
        """
        result = self.db.fetch_one(query, (notif_id,))
        
        if result:
            return Notification(
                id=result[0],
                alert_id=result[1],
                user_id=result[2],
                message=result[3],
                sent_at=result[4],
                is_read=bool(result[5])
            )
        return None
    
    def get_user_notifications(self, user_id: int, unread_only: bool = False) -> List[Notification]:
        """
        Get all notifications for a user
        
        Args:
            user_id: User ID
            unread_only: If True, only return unread notifications
            
        Returns:
            List of Notification objects
        """
        query = """
            SELECT id, alert_id, user_id, message, sent_at, is_read
            FROM notifications WHERE user_id = ?
        """
        
        if unread_only:
            query += " AND is_read = 0"
        
        query += " ORDER BY sent_at DESC"
        
        results = self.db.fetch_all(query, (user_id,))
        
        notifications = []
        for result in results:
            notif = Notification(
                id=result[0],
                alert_id=result[1],
                user_id=result[2],
                message=result[3],
                sent_at=result[4],
                is_read=bool(result[5])
            )
            notifications.append(notif)
        
        return notifications
    
    def get_alert_notifications(self, alert_id: int) -> List[Notification]:
        """
        Get all notifications for an alert
        
        Args:
            alert_id: Alert ID
            
        Returns:
            List of Notification objects
        """
        query = """
            SELECT id, alert_id, user_id, message, sent_at, is_read
            FROM notifications WHERE alert_id = ? ORDER BY sent_at DESC
        """
        results = self.db.fetch_all(query, (alert_id,))
        
        notifications = []
        for result in results:
            notif = Notification(
                id=result[0],
                alert_id=result[1],
                user_id=result[2],
                message=result[3],
                sent_at=result[4],
                is_read=bool(result[5])
            )
            notifications.append(notif)
        
        return notifications
    
    def mark_as_read(self, notif_id: int) -> tuple[bool, str]:
        """
        Mark a notification as read
        
        Args:
            notif_id: Notification ID
            
        Returns:
            Tuple of (success, message)
        """
        query = "UPDATE notifications SET is_read = 1 WHERE id = ?"
        success = self.db.execute_query(query, (notif_id,))
        
        return (True, "✓ Marked as read") if success else (False, "✗ Update failed")
    
    def mark_all_as_read(self, user_id: int) -> tuple[bool, str]:
        """
        Mark all notifications for a user as read
        
        Args:
            user_id: User ID
            
        Returns:
            Tuple of (success, message)
        """
        query = "UPDATE notifications SET is_read = 1 WHERE user_id = ? AND is_read = 0"
        success = self.db.execute_query(query, (user_id,))
        
        return (True, "✓ All marked as read") if success else (False, "✗ Update failed")
    
    def get_unread_count(self, user_id: int) -> int:
        """
        Get count of unread notifications for a user
        
        Args:
            user_id: User ID
            
        Returns:
            Count of unread notifications
        """
        query = "SELECT COUNT(*) FROM notifications WHERE user_id = ? AND is_read = 0"
        result = self.db.fetch_one(query, (user_id,))
        return result[0] if result else 0
    
    def delete_notification(self, notif_id: int) -> tuple[bool, str]:
        """
        Delete a notification
        
        Args:
            notif_id: Notification ID
            
        Returns:
            Tuple of (success, message)
        """
        query = "DELETE FROM notifications WHERE id = ?"
        success = self.db.execute_query(query, (notif_id,))
        
        return (True, "✓ Notification deleted") if success else (False, "✗ Deletion failed")
    
    def _log_notification(self, alert_id: int, user_id: int, message: str):
        """
        Log notification to file and database
        
        Args:
            alert_id: Alert ID
            user_id: User ID
            message: Message content
        """
        # Log to file
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                log_entry = f"[{timestamp}] Alert {alert_id} -> User {user_id}: {message}\n"
                f.write(log_entry)
        except IOError as e:
            print(f"✗ Failed to write to log file: {e}")
        
        # Log to database
        query = """
            INSERT INTO alert_logs (alert_id, action, details)
            VALUES (?, ?, ?)
        """
        self.db.execute_query(query, (alert_id, 'notification_sent', f"User {user_id}: {message}"))
    
    def simulate_console_alert(self, alert_id: int, incident_type: str, 
                              location: str, severity: str, description: str):
        """
        Simulate sending alert via console output
        
        Args:
            alert_id: Alert ID
            incident_type: Type of incident
            location: Location of incident
            severity: Severity level
            description: Alert description
        """
        severity_symbols = {
            'low': '🟡',
            'medium': '🟠',
            'high': '🔴',
            'critical': '⛔'
        }
        
        symbol = severity_symbols.get(severity, '⚠️')
        
        print("\n" + "="*60)
        print(f"{symbol} EMERGENCY ALERT #{alert_id} {symbol}")
        print("="*60)
        print(f"Incident Type: {incident_type}")
        print(f"Location: {location}")
        print(f"Severity: {severity.upper()}")
        print(f"Description: {description}")
        print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*60 + "\n")
