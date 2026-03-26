"""
User Model
Represents user data and operations
"""

from dataclasses import dataclass
from datetime import datetime
import hashlib

@dataclass
class User:
    """User data model"""
    id: int = None
    name: str = None
    email: str = None
    phone: str = None
    location: str = None
    password_hash: str = None
    role: str = "citizen"
    theme_preference: str = "light"
    created_at: datetime = None
    is_admin: bool = False
    
    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash password using SHA256
        
        Args:
            password: Plain text password
            
        Returns:
            Hashed password
        """
        return hashlib.sha256(password.encode()).hexdigest()
    
    def to_dict(self) -> dict:
        """Convert user to dictionary"""
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'location': self.location,
            'role': self.role,
            'theme_preference': self.theme_preference,
            'is_admin': self.is_admin,
            'created_at': self.created_at
        }
