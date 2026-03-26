"""
Notification Model
Represents notification data and operations
"""

from dataclasses import dataclass
from datetime import datetime

@dataclass
class Notification:
    """Notification data model"""
    id: int = None
    alert_id: int = None
    user_id: int = None
    message: str = None
    sent_at: datetime = None
    is_read: bool = False
    
    def to_dict(self) -> dict:
        """Convert notification to dictionary"""
        return {
            'id': self.id,
            'alert_id': self.alert_id,
            'user_id': self.user_id,
            'message': self.message,
            'sent_at': self.sent_at,
            'is_read': self.is_read
        }
