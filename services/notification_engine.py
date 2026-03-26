"""
Enhanced Notification Engine
Advanced notification system with location-based filtering, priority handling, and multi-channel delivery
"""

import json
import smtplib
from typing import Optional, List, Dict
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from database import DatabaseManager
from models import Notification, Alert, User


class NotificationEngine:
    """Advanced notification engine with multi-channel delivery"""
    
    def __init__(self, db_manager: DatabaseManager, 
                 log_file: str = "notifications.log",
                 enable_email: bool = False,
                 smtp_config: Dict = None):
        """
        Initialize notification engine
        
        Args:
            db_manager: DatabaseManager instance
            log_file: Path to notification log file
            enable_email: Enable email notifications
            smtp_config: SMTP configuration for email
        """
        self.db = db_manager
        self.log_file = log_file
        self.enable_email = enable_email
        self.smtp_config = smtp_config or {
            'server': 'smtp.gmail.com',
            'port': 587,
            'sender_email': 'alerts@emergencysystem.com',
            'sender_password': 'demo_password'
        }
        
        # Notification channels
        self.channels = {
            'console': self._send_console,
            'log': self._send_log,
            'database': self._send_database,
            'email': self._send_email if enable_email else None,
            'sms': self._send_sms  # Simulated
        }
    
    def process_alert(self, alert: Alert, reporter: User,
                     channels: List[str] = ['console', 'log', 'database'],
                     location_based: bool = True) -> Dict:
        """
        Process alert and send notifications
        
        Args:
            alert: Alert object
            reporter: User who reported the alert
            channels: Notification channels to use
            location_based: Send only to users in same location
            
        Returns:
            Dictionary with notification results
        """
        
        result = {
            'alert_id': alert.id,
            'total_notifications': 0,
            'sent_by_channel': {},
            'sent_to_users': [],
            'errors': []
        }
        
        # Get affected users
        affected_users = self._get_affected_users(alert, location_based, reporter.id)
        
        for user in affected_users:
            # Generate notification message
            message = self._generate_message(alert)
            
            # Send via each channel
            for channel in channels:
                if channel not in self.channels:
                    continue
                
                handler = self.channels[channel]
                if handler:
                    try:
                        handler(alert, user, message, reporter)
                        
                        # Track success
                        if channel not in result['sent_by_channel']:
                            result['sent_by_channel'][channel] = 0
                        result['sent_by_channel'][channel] += 1
                        
                    except Exception as e:
                        result['errors'].append(f"{channel}: {str(e)}")
            
            # Create database notification record
            self._create_notification_record(alert.id, user.id, message)
            result['sent_to_users'].append(user.id)
        
        result['total_notifications'] = len(affected_users)
        return result
    
    def _get_affected_users(self, alert: Alert, location_based: bool,
                           exclude_user_id: int) -> List[User]:
        """Get users who should receive notification"""
        
        if location_based:
            # Send only to users in same location
            query = """
                SELECT id, name, email, phone, location, password_hash, created_at, is_admin
                FROM users 
                WHERE LOWER(location) = LOWER(?) AND id != ?
            """
            results = self.db.fetch_all(query, (alert.location, exclude_user_id))
        else:
            # Send to all users
            query = """
                SELECT id, name, email, phone, location, password_hash, created_at, is_admin
                FROM users WHERE id != ?
            """
            results = self.db.fetch_all(query, (exclude_user_id,))
        
        users = []
        for result in results:
            user = User(
                id=result[0],
                name=result[1],
                email=result[2],
                phone=result[3],
                location=result[4],
                password_hash=result[5],
                created_at=result[6],
                is_admin=bool(result[7])
            )
            users.append(user)
        
        return users
    
    def _generate_message(self, alert: Alert) -> str:
        """Generate formatted notification message"""
        
        emoji_map = {
            'Fire': '🔥',
            'Accident': '🚗',
            'Robbery': '🔓',
            'Medical Emergency': '🏥',
            'Natural Disaster': '⛈️',
            'Bomb Alert': '💣',
            'Riot/Violence': '⚔️',
            'Power Outage': '⚡',
            'Water Emergency': '💧',
            'Other': '⚠️'
        }
        
        severity_symbols = {
            'low': '[LOW]',
            'medium': '[MEDIUM]',
            'high': '[HIGH]',
            'critical': '[CRITICAL⚠️]'
        }
        
        emoji = emoji_map.get(alert.incident_type, '⚠️')
        severity_sym = severity_symbols.get(alert.severity, '[ALERT]')
        
        return (f"{emoji} {severity_sym} {alert.incident_type} reported at {alert.location} - "
                f"{alert.description[:50]}... Stay Safe!")
    
    def _send_console(self, alert: Alert, user: User, message: str, reporter: User):
        """Send notification to console"""
        
        severity_colors = {
            'low': '\033[93m',      # Yellow
            'medium': '\033[94m',   # Blue
            'high': '\033[91m',     # Red
            'critical': '\033[95m'  # Magenta
        }
        
        reset = '\033[0m'
        color = severity_colors.get(alert.severity, '\033[0m')
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        print(f"\n{color}")
        print("=" * 70)
        print(f"[{timestamp}] 📢 NOTIFICATION FOR: {user.name}")
        print("=" * 70)
        print(f"Message: {message}")
        print(f"Location: {alert.location}")
        print(f"Reported By: {reporter.name}")
        print("=" * 70)
        print(f"{reset}")
    
    def _send_log(self, alert: Alert, user: User, message: str, reporter: User):
        """Log notification to file"""
        
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                log_entry = (
                    f"[{timestamp}] ALERT_ID:{alert.id} | USER:{user.name}({user.id}) | "
                    f"SEVERITY:{alert.severity.upper()} | MESSAGE:{message}\n"
                )
                f.write(log_entry)
        except IOError as e:
            raise Exception(f"Failed to write to log: {e}")
    
    def _send_database(self, alert: Alert, user: User, message: str, reporter: User):
        """Store notification in database"""
        
        query = """
            INSERT INTO notifications (alert_id, user_id, message)
            VALUES (?, ?, ?)
        """
        success = self.db.execute_query(query, (alert.id, user.id, message))
        if not success:
            raise Exception("Failed to store notification in database")
    
    def _send_email(self, alert: Alert, user: User, message: str, reporter: User):
        """Send email notification (requires email configuration)"""
        
        if not user.email or '@' not in user.email:
            return
        
        try:
            subject = f"🚨 Emergency Alert: {alert.incident_type}"
            
            html_body = f"""
            <html>
                <body style="font-family: Arial, sans-serif;">
                    <h2 style="color: #d32f2f;">⚠️ Emergency Alert</h2>
                    <p><strong>Message:</strong> {message}</p>
                    <hr>
                    <p><strong>Incident Type:</strong> {alert.incident_type}</p>
                    <p><strong>Location:</strong> {alert.location}</p>
                    <p><strong>Severity:</strong> <span style="color: red;">{alert.severity.upper()}</span></p>
                    <p><strong>Description:</strong> {alert.description}</p>
                    <p><strong>Reported By:</strong> {reporter.name}</p>
                    <p><strong>Time:</strong> {alert.timestamp}</p>
                    <hr>
                    <p style="color: #999; font-size: 12px;">
                        This is an automated notification from the Emergency Alert System.
                    </p>
                </body>
            </html>
            """
            
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.smtp_config['sender_email']
            msg['To'] = user.email
            
            part = MIMEText(html_body, 'html')
            msg.attach(part)
            
            # In production, uncomment to actually send:
            # server = smtplib.SMTP(self.smtp_config['server'], self.smtp_config['port'])
            # server.starttls()
            # server.login(self.smtp_config['sender_email'], self.smtp_config['sender_password'])
            # server.send_message(msg)
            # server.quit()
            
            # For now, just simulate
            print(f"  📧 Email would be sent to {user.email}")
            
        except Exception as e:
            raise Exception(f"Email send failed: {e}")
    
    def _send_sms(self, alert: Alert, user: User, message: str, reporter: User):
        """Send SMS notification (simulated - Twilio integration optional)"""
        
        if not user.phone:
            return
        
        # Simulated SMS
        sms_message = f"EMERGENCY: {alert.incident_type} at {alert.location}. {alert.description[:40]}..."
        
        print(f"  📱 SMS would be sent to {user.phone}: {sms_message}")
        
        # For production Twilio integration:
        # from twilio.rest import Client
        # client = Client(account_sid, auth_token)
        # client.messages.create(to=user.phone, from_="+1234567890", body=sms_message)
    
    def _create_notification_record(self, alert_id: int, user_id: int, message: str):
        """Create notification record in database"""
        
        query = """
            INSERT INTO notifications (alert_id, user_id, message)
            VALUES (?, ?, ?)
        """
        self.db.execute_query(query, (alert_id, user_id, message))
    
    def get_user_notifications(self, user_id: int, unread_only: bool = False,
                              limit: int = 50) -> List[Dict]:
        """Get user's notifications with details"""
        
        query = """
            SELECT n.id, n.alert_id, n.message, n.sent_at, n.is_read,
                   a.incident_type, a.location, a.severity
            FROM notifications n
            JOIN alerts a ON n.alert_id = a.id
            WHERE n.user_id = ?
        """
        
        if unread_only:
            query += " AND n.is_read = 0"
        
        query += " ORDER BY n.sent_at DESC LIMIT ?"
        
        results = self.db.fetch_all(query, (user_id, limit))
        
        notifications = []
        for result in results:
            notif = {
                'id': result[0],
                'alert_id': result[1],
                'message': result[2],
                'sent_at': result[3],
                'is_read': bool(result[4]),
                'incident_type': result[5],
                'location': result[6],
                'severity': result[7]
            }
            notifications.append(notif)
        
        return notifications
    
    def process_alert_background(self, alert: Dict, user: Dict) -> Dict:
        """
        Process alert for background task (simplified version)
        
        Args:
            alert: Alert dictionary from database query
            user: User dictionary with contact information
            
        Returns:
            Processing results
        """
        
        try:
            # Create alert object mockup for message generation
            message = f"🚨 ALERT: {alert.get('incident_type', 'Unknown')} at {alert.get('location', 'Unknown')}\n"
            message += f"Severity: {alert.get('severity', 'Unknown').upper()}\n"
            message += f"Description: {alert.get('description', 'No details available')}\n"
            message += f"Alert ID: {alert.get('id', 'Unknown')}"
            
            # Log the notification
            self._log_notification(f"Background processing - Alert {alert.get('id')}", user.get('email', 'unknown'))
            
            # Store in database
            notification_query = """
                INSERT INTO notifications (user_id, alert_id, message, sent_at)
                VALUES (?, ?, ?, ?)
            """

            self.db.execute_query(notification_query, (
                user['id'],
                alert['id'],
                message,
                datetime.now().isoformat()
            ))
            
            return {
                'success': True,
                'alert_id': alert['id'],
                'user_id': user['id'],
                'message': 'Notification processed and stored'
            }
        
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'alert_id': alert.get('id')
            }
    
    def _log_notification(self, action: str, recipient: str):
        """Log notification action"""
        
        try:
            with open(self.log_file, 'a') as f:
                timestamp = datetime.now().isoformat()
                f.write(f"[{timestamp}] {action} - To: {recipient}\n")
        except:
            pass  # Silent fail if log file not writable
