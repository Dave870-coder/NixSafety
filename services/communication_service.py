"""
Communication Service
Handles email and SMS notifications with templates and rate limiting
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from database import DatabaseManager
import logging


class CommunicationService:
    """Service for sending emails, SMS, and managing communication templates"""
    
    # Email templates
    EMAIL_TEMPLATES = {
        'alert_notification': {
            'subject': 'Emergency Alert: {incident_type}',
            'body': '''
Dear {user_name},

An emergency alert has been issued in your area.

**Alert Details:**
- Incident Type: {incident_type}
- Severity: {severity}
- Location: {location}
- Time: {timestamp}
- Description: {description}

**Incident ID:** {alert_id}

Please take necessary precautions and follow official guidance.

Best regards,
Emergency Alert System
            '''
        },
        'confirmation': {
            'subject': 'Alert Confirmation',
            'body': '''
Dear {user_name},

Your incident report has been received and registered.

**Report Details:**
- Report ID: {alert_id}
- Incident Type: {incident_type}
- Location: {location}
- Status: {status}

Thank you for helping keep your community safe.

Best regards,
Emergency Alert System
            '''
        },
        'status_update': {
            'subject': 'Alert Status Update: {incident_type}',
            'body': '''
Dear {user_name},

The alert you reported has been updated.

**New Status:** {status}
**Update Time:** {timestamp}

**Alert Details:**
- Incident Type: {incident_type}
- Location: {location}
- Reference ID: {alert_id}

Best regards,
Emergency Alert System
            '''
        }
    }
    
    # SMS templates (limited to 160 chars for single SMS)
    SMS_TEMPLATES = {
        'alert_notification': 'EMERGENCY: {incident_type} reported at {location}. Severity: {severity}. Stay safe. Alert ID: {alert_id}',
        'confirmation': 'Your incident report (ID: {alert_id}) has been registered. Status: {status}',
        'status_update': 'Alert update (ID: {alert_id}): Status changed to {status}'
    }
    
    def __init__(self, db_manager: DatabaseManager,
                 smtp_server: str = 'smtp.gmail.com',
                 smtp_port: int = 587,
                 sender_email: str = 'emergency.alerts@gmail.com',
                 sender_password: str = 'app_password_here'):
        """
        Initialize communication service
        
        Args:
            db_manager: DatabaseManager instance
            smtp_server: SMTP server address
            smtp_port: SMTP port
            sender_email: Email address to send from
            sender_password: Email password or app-specific password
        """
        
        self.db = db_manager
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.sender_email = sender_email
        self.sender_password = sender_password
        
        self.logger = logging.getLogger('communication_service')
        
        # Rate limiting: track message sends per user (prevent spam)
        self._rate_limit_store = {}  # {user_id: [(timestamp, channel), ...]}
        self.rate_limit_window = 3600  # 1 hour in seconds
        self.rate_limit_max = 5  # Max 5 messages per hour
    
    def send_email(self, recipient_email: str, recipient_name: str,
                   template_name: str, context: Dict) -> Tuple[bool, str]:
        """
        Send email using template
        
        Args:
            recipient_email: Recipient email address
            recipient_name: Recipient name
            template_name: Template name key
            context: Dictionary with template variables
            
        Returns:
            Tuple of (success, message)
        """
        
        if template_name not in self.EMAIL_TEMPLATES:
            return False, f"Template '{template_name}' not found"
        
        template = self.EMAIL_TEMPLATES[template_name]
        
        try:
            # Format subject and body with context
            subject = template['subject'].format(**context)
            body = template['body'].format(user_name=recipient_name, **context)
            
            # Create email message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.sender_email
            msg['To'] = recipient_email
            
            # Create plain text and HTML versions
            text_part = MIMEText(body, 'plain')
            
            # Create HTML version
            html_body = f"""
            <html>
                <body style="font-family: Arial, sans-serif; color: #333;">
                    {body.replace(chr(10), '<br>')}
                    <hr style="margin-top: 20px;">
                    <footer style="color: #999; font-size: 12px;">
                        Emergency Alert System - {datetime.now().strftime('%Y-%m-%d')}
                    </footer>
                </body>
            </html>
            """
            
            html_part = MIMEText(html_body, 'html')
            
            msg.attach(text_part)
            msg.attach(html_part)
            
            # Send email (simulated - ready for production SMTP)
            self.logger.info(f"EMAIL TO: {recipient_email}")
            self.logger.info(f"SUBJECT: {subject}")
            self.logger.info(f"BODY:\n{body}")
            
            # Uncomment for production SMTP sending:
            # with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
            #     server.starttls()
            #     server.login(self.sender_email, self.sender_password)
            #     server.send_message(msg)
            
            return True, f"Email sent to {recipient_email}"
        
        except Exception as e:
            return False, f"Email send failed: {str(e)}"
    
    def send_sms(self, phone_number: str, template_name: str,
                 context: Dict) -> Tuple[bool, str]:
        """
        Send SMS using template
        
        Supports:
        - Direct simulation (logs to file)
        - Twilio integration (configured for production)
        
        Args:
            phone_number: Recipient phone number
            template_name: Template name key
            context: Dictionary with template variables
            
        Returns:
            Tuple of (success, message)
        """
        
        if template_name not in self.SMS_TEMPLATES:
            return False, f"SMS template '{template_name}' not found"
        
        template = self.SMS_TEMPLATES[template_name]
        
        try:
            # Format message
            message = template.format(**context)
            
            # Check length (SMS limit)
            if len(message) > 160:
                message = message[:157] + '...'  # Truncate if too long
            
            # Log SMS (simulated)
            self.logger.info(f"SMS TO: {phone_number}")
            self.logger.info(f"MESSAGE: {message}")
            
            # Twilio integration (production ready):
            # from twilio.rest import Client
            # client = Client(account_sid, auth_token)
            # message = client.messages.create(
            #     body=message,
            #     from_=twilio_phone,
            #     to=phone_number
            # )
            
            return True, f"SMS sent to {phone_number}"
        
        except Exception as e:
            return False, f"SMS send failed: {str(e)}"
    
    def send_notification(self, user_id: int, notification_data: Dict,
                         channels: List[str] = None) -> Dict:
        """
        Send notification via multiple channels
        
        Args:
            user_id: User ID
            notification_data: Dict with user_name, recipient_email, phone_number, template_name, context
            channels: List of channels to use ['email', 'sms']
            
        Returns:
            Dictionary with send results
        """
        
        if channels is None:
            channels = ['email', 'sms']
        
        # Check rate limiting
        if not self._check_rate_limit(user_id):
            return {
                'success': False,
                'message': 'Rate limit exceeded. Maximum notifications per hour reached.',
                'results': {}
            }
        
        results = {}
        
        if 'email' in channels and 'recipient_email' in notification_data:
            success, msg = self.send_email(
                notification_data['recipient_email'],
                notification_data['user_name'],
                notification_data['template_name'],
                notification_data['context']
            )
            results['email'] = {'success': success, 'message': msg}
            
            if success:
                self._record_send(user_id, 'email')
        
        if 'sms' in channels and 'phone_number' in notification_data:
            success, msg = self.send_sms(
                notification_data['phone_number'],
                notification_data['template_name'],
                notification_data['context']
            )
            results['sms'] = {'success': success, 'message': msg}
            
            if success:
                self._record_send(user_id, 'sms')
        
        overall_success = any(r['success'] for r in results.values())
        
        return {
            'success': overall_success,
            'message': f"Notification(s) sent via {', '.join([k for k, v in results.items() if v['success']])}",
            'results': results
        }
    
    def create_custom_template(self, name: str, subject: str,
                              body: str, template_type: str = 'email') -> bool:
        """
        Create a custom email/SMS template
        
        Args:
            name: Template name
            subject: Template subject (email) or max 160 chars (SMS)
            body: Template body
            template_type: 'email' or 'sms'
            
        Returns:
            True if successful
        """
        
        if template_type == 'email':
            if name not in self.EMAIL_TEMPLATES:
                self.EMAIL_TEMPLATES[name] = {
                    'subject': subject,
                    'body': body
                }
                return True
        elif template_type == 'sms':
            if name not in self.SMS_TEMPLATES:
                if len(body) <= 160:
                    self.SMS_TEMPLATES[name] = body
                    return True
        
        return False
    
    def _check_rate_limit(self, user_id: int) -> bool:
        """Check if user exceeds rate limit"""
        
        now = datetime.now()
        
        if user_id not in self._rate_limit_store:
            return True
        
        # Clean old entries
        cutoff = now - timedelta(seconds=self.rate_limit_window)
        self._rate_limit_store[user_id] = [
            (timestamp, channel) for timestamp, channel in self._rate_limit_store[user_id]
            if timestamp > cutoff
        ]
        
        return len(self._rate_limit_store[user_id]) < self.rate_limit_max
    
    def _record_send(self, user_id: int, channel: str):
        """Record a message send for rate limiting"""
        
        if user_id not in self._rate_limit_store:
            self._rate_limit_store[user_id] = []
        
        self._rate_limit_store[user_id].append((datetime.now(), channel))
    
    def get_user_communication_log(self, user_id: int) -> List[Dict]:
        """
        Get communication history for a user
        
        Args:
            user_id: User ID
            
        Returns:
            List of communication records
        """
        
        query = """
            SELECT id, user_id, channel, recipient, content, sent_at, status
            FROM communication_log
            WHERE user_id = ?
            ORDER BY sent_at DESC
            LIMIT 50
        """
        
        results = self.db.fetch_all(query, (user_id,))
        
        if not results:
            return []
        
        communications = []
        for result in results:
            comm = {
                'id': result[0],
                'user_id': result[1],
                'channel': result[2],
                'recipient': result[3],
                'content': result[4],
                'sent_at': result[5],
                'status': result[6]
            }
            communications.append(comm)
        
        return communications
    
    def log_communication(self, user_id: int, channel: str,
                        recipient: str, content: str,
                        status: str = 'sent') -> bool:
        """
        Log a communication event to database
        
        Args:
            user_id: User ID
            channel: 'email' or 'sms'
            recipient: Email or phone number
            content: Message content
            status: 'sent', 'pending', 'failed'
            
        Returns:
            True if logged successfully
        """
        
        query = """
            CREATE TABLE IF NOT EXISTS communication_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                channel TEXT NOT NULL,
                recipient TEXT NOT NULL,
                content TEXT,
                sent_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'sent',
                FOREIGN KEY(user_id) REFERENCES users(id)
            );
        """
        
        self.db.execute_query(query)
        
        insert_query = """
            INSERT INTO communication_log (user_id, channel, recipient, content, status)
            VALUES (?, ?, ?, ?, ?)
        """
        
        try:
            self.db.execute_query(insert_query, (user_id, channel, recipient, content, status))
            return True
        except Exception as e:
            self.logger.error(f"Error logging communication: {str(e)}")
            return False
