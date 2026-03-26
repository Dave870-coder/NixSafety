"""
User Management Service
Handles user registration, authentication, and management
"""

import re
from typing import Optional, List
from database import DatabaseManager
from models import User

class UserService:
    """Service for user-related operations"""

    VALID_ROLES = {'citizen', 'community_security', 'government_security'}
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize user service
        
        Args:
            db_manager: DatabaseManager instance
        """
        self.db = db_manager
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """
        Validate email format
        
        Args:
            email: Email address to validate
            
        Returns:
            True if valid, False otherwise
        """
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def validate_phone(phone: str) -> bool:
        """
        Validate phone format (basic: 10-15 digits)
        
        Args:
            phone: Phone number to validate
            
        Returns:
            True if valid, False otherwise
        """
        phone_clean = ''.join(c for c in phone if c.isdigit())
        return 10 <= len(phone_clean) <= 15
    
    def register_user(self, name: str, email: str, phone: str,
                     location: str, password: str,
                     role: str = 'citizen') -> tuple[bool, str]:
        """
        Register a new user
        
        Args:
            name: User's full name
            email: User's email
            phone: User's phone number
            location: User's location
            password: User's password (plain text, will be hashed)
            role: citizen, community_security, or government_security
            
        Returns:
            Tuple of (success, message)
        """
        # Validate inputs
        if not name or len(name.strip()) < 2:
            return False, "✗ Name must be at least 2 characters"
        
        if not self.validate_email(email):
            return False, "✗ Invalid email format"
        
        if not self.validate_phone(phone):
            return False, "✗ Invalid phone format (10-15 digits)"
        
        if not location or len(location.strip()) < 2:
            return False, "✗ Location must be specified"
        
        if len(password) < 6:
            return False, "✗ Password must be at least 6 characters"

        if role not in self.VALID_ROLES:
            return False, "✗ Invalid role selected"
        
        # Check if email already exists
        query = "SELECT id FROM users WHERE email = ?"
        existing = self.db.fetch_one(query, (email,))
        if existing:
            return False, "✗ Email already registered"
        
        # Hash password
        password_hash = User.hash_password(password)
        
        # Insert user
        query = """
            INSERT INTO users (name, email, phone, location, password_hash, role)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        success = self.db.execute_query(query, (name, email, phone, location, password_hash, role))
        
        if success:
            return True, "✓ User registered successfully"
        else:
            return False, "✗ Registration failed"
    
    def authenticate_user(self, identifier: str, password: str,
                          role: str = None) -> Optional[User]:
        """
        Authenticate user with name (or email fallback) and password
        
        Args:
            identifier: User's name for login (email also supported for compatibility)
            password: User's password (plain text)
            role: Optional role constraint
            
        Returns:
            User object if authenticated, None otherwise
        """
        password_hash = User.hash_password(password)
        query = """
                        SELECT id, name, email, phone, location, password_hash, role, theme_preference, created_at, is_admin
            FROM users
            WHERE (LOWER(name) = LOWER(?) OR LOWER(email) = LOWER(?))
              AND password_hash = ?
        """
        params = [identifier, identifier, password_hash]
        if role:
            query += " AND role = ?"
            params.append(role)

        result = self.db.fetch_one(query, tuple(params))
        
        if result:
            user = User(
                id=result[0],
                name=result[1],
                email=result[2],
                phone=result[3],
                location=result[4],
                password_hash=result[5],
                role=result[6] or 'citizen',
                theme_preference=result[7] or 'light',
                created_at=result[8],
                is_admin=bool(result[9])
            )
            return user
        return None
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """
        Get user by ID
        
        Args:
            user_id: User's ID
            
        Returns:
            User object or None if not found
        """
        query = """
            SELECT id, name, email, phone, location, password_hash, role, theme_preference, created_at, is_admin
            FROM users WHERE id = ?
        """
        result = self.db.fetch_one(query, (user_id,))
        
        if result:
            return User(
                id=result[0],
                name=result[1],
                email=result[2],
                phone=result[3],
                location=result[4],
                password_hash=result[5],
                role=result[6] or 'citizen',
                theme_preference=result[7] or 'light',
                created_at=result[8],
                is_admin=bool(result[9])
            )
        return None
    
    def get_all_users(self) -> List[User]:
        """
        Get all users
        
        Returns:
            List of User objects
        """
        query = """
            SELECT id, name, email, phone, location, password_hash, role, theme_preference, created_at, is_admin
            FROM users ORDER BY created_at DESC
        """
        results = self.db.fetch_all(query)
        
        users = []
        for result in results:
            user = User(
                id=result[0],
                name=result[1],
                email=result[2],
                phone=result[3],
                location=result[4],
                password_hash=result[5],
                role=result[6] or 'citizen',
                theme_preference=result[7] or 'light',
                created_at=result[8],
                is_admin=bool(result[9])
            )
            users.append(user)
        
        return users
    
    def update_user(self, user_id: int, name: str = None, 
                   phone: str = None, location: str = None) -> tuple[bool, str]:
        """
        Update user information
        
        Args:
            user_id: User's ID
            name: New name (optional)
            phone: New phone (optional)
            location: New location (optional)
            
        Returns:
            Tuple of (success, message)
        """
        updates = []
        params = []
        
        if name and len(name.strip()) >= 2:
            updates.append("name = ?")
            params.append(name)
        
        if phone and self.validate_phone(phone):
            updates.append("phone = ?")
            params.append(phone)
        
        if location and len(location.strip()) >= 2:
            updates.append("location = ?")
            params.append(location)
        
        if not updates:
            return False, "✗ No valid updates provided"
        
        params.append(user_id)
        query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
        
        success = self.db.execute_query(query, tuple(params))
        return (True, "✓ User updated successfully") if success else (False, "✗ Update failed")
    
    def delete_user(self, user_id: int) -> tuple[bool, str]:
        """
        Delete a user
        
        Args:
            user_id: User's ID
            
        Returns:
            Tuple of (success, message)
        """
        query = "DELETE FROM users WHERE id = ?"
        success = self.db.execute_query(query, (user_id,))
        return (True, "✓ User deleted successfully") if success else (False, "✗ Deletion failed")
    
    def get_user_count(self) -> int:
        """Get total number of users"""
        query = "SELECT COUNT(*) FROM users"
        result = self.db.fetch_one(query)
        return result[0] if result else 0

    def get_users_by_role(self, role: str) -> List[User]:
        """Get users for a specific role."""
        if role not in self.VALID_ROLES:
            return []

        query = """
            SELECT id, name, email, phone, location, password_hash, role, theme_preference, created_at, is_admin
            FROM users WHERE role = ? ORDER BY created_at DESC
        """
        results = self.db.fetch_all(query, (role,))
        users = []
        for result in results:
            users.append(User(
                id=result[0],
                name=result[1],
                email=result[2],
                phone=result[3],
                location=result[4],
                password_hash=result[5],
                role=result[6] or 'citizen',
                theme_preference=result[7] or 'light',
                created_at=result[8],
                is_admin=bool(result[9])
            ))
        return users

    def update_theme_preference(self, user_id: int, mode: str) -> tuple[bool, str]:
        """Save user-specific theme preference (light/dark)."""
        if mode not in {'light', 'dark'}:
            return False, "✗ Invalid theme mode"

        success = self.db.execute_query(
            "UPDATE users SET theme_preference = ? WHERE id = ?",
            (mode, user_id)
        )
        return (True, "✓ Theme preference updated") if success else (False, "✗ Theme update failed")
