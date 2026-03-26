"""
Alert Model
Represents emergency alert data and operations
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

class IncidentType(Enum):
    """Supported incident types"""
    FIRE = "Fire"
    ACCIDENT = "Accident"
    ROBBERY = "Robbery"
    MEDICAL = "Medical Emergency"
    NATURAL_DISASTER = "Natural Disaster"
    BOMB = "Bomb Alert"
    RIOT = "Riot/Violence"
    POWER_OUTAGE = "Power Outage"
    WATER_EMERGENCY = "Water Emergency"
    OTHER = "Other"

class Severity(Enum):
    """Alert severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertStatus(Enum):
    """Status of an alert"""
    ACTIVE = "active"
    RESOLVED = "resolved"
    INVESTIGATING = "investigating"
    FALSE_ALARM = "false_alarm"

@dataclass
class Alert:
    """Alert data model"""
    id: int = None
    user_id: int = None
    incident_type: str = None
    description: str = None
    location: str = None
    street_address: str = None
    zip_code: str = None
    latitude: float = None
    longitude: float = None
    photo_path: str = None
    severity: str = "medium"
    timestamp: datetime = None
    status: str = "active"
    verification_status: str = "pending"
    verification_note: str = None
    verified_by: int = None
    verified_at: datetime = None
    escalated_to_government: bool = False
    escalated_at: datetime = None
    
    def to_dict(self) -> dict:
        """Convert alert to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'incident_type': self.incident_type,
            'description': self.description,
            'location': self.location,
            'street_address': self.street_address,
            'zip_code': self.zip_code,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'photo_path': self.photo_path,
            'severity': self.severity,
            'timestamp': self.timestamp,
            'status': self.status,
            'verification_status': self.verification_status,
            'verification_note': self.verification_note,
            'verified_by': self.verified_by,
            'verified_at': self.verified_at,
            'escalated_to_government': self.escalated_to_government,
            'escalated_at': self.escalated_at
        }
    
    def get_severity_color(self) -> str:
        """Get color representation for severity level"""
        colors = {
            'low': '#FFFF00',      # Yellow
            'medium': '#FFA500',   # Orange
            'high': '#FF6347',     # Red
            'critical': '#8B0000'  # Dark red
        }
        return colors.get(self.severity, '#FFA500')
    
    def get_icon(self) -> str:
        """Get icon representation for incident type"""
        icons = {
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
        return icons.get(self.incident_type, '⚠️')
