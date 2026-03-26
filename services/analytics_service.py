"""
Analytics Service
Dashboard analytics and statistics for admin users
"""

from typing import Dict, List
from datetime import datetime, timedelta
from database import DatabaseManager
from collections import Counter, defaultdict


class AnalyticsService:
    """Service for generating analytics and dashboard statistics"""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize analytics service
        
        Args:
            db_manager: DatabaseManager instance
        """
        self.db = db_manager
    
    def get_dashboard_stats(self) -> Dict:
        """
        Get comprehensive dashboard statistics
        
        Returns:
            Dictionary with all dashboard metrics
        """
        
        stats = {
            'timestamp': datetime.now().isoformat(),
            'system_overview': self._get_system_overview(),
            'alert_metrics': self._get_alert_metrics(),
            'user_metrics': self._get_user_metrics(),
            'severity_distribution': self._get_severity_distribution(),
            'incident_type_distribution': self._get_incident_type_distribution(),
            'recent_alerts': self._get_recent_alerts(10),
            'top_locations': self._get_top_locations(),
            'time_series': self._get_time_series_data(),
            'notification_metrics': self._get_notification_metrics()
        }
        
        return stats
    
    def _get_system_overview(self) -> Dict:
        """Get high-level system overview"""
        
        return {
            'total_users': self._count_users(),
            'total_alerts': self._count_alerts(),
            'active_alerts': self._count_active_alerts(),
            'resolved_alerts': self._count_alerts_by_status('resolved'),
            'investigating_alerts': self._count_alerts_by_status('investigating'),
            'false_alarms': self._count_alerts_by_status('false_alarm'),
            'total_notifications_sent': self._count_notifications()
        }
    
    def _get_alert_metrics(self) -> Dict:
        """Get alert-related metrics"""
        
        total = self._count_alerts()
        
        return {
            'total_alerts': total,
            'average_alerts_per_day': self._get_average_alerts_per_day(),
            'alerts_last_24h': self._count_alerts_by_time_range(24),
            'alerts_last_7d': self._count_alerts_by_time_range(24*7),
            'alerts_last_30d': self._count_alerts_by_time_range(24*30),
            'most_common_type': self._get_most_common_incident_type(),
            'most_critical_location': self._get_location_with_most_alerts()
        }
    
    def _get_user_metrics(self) -> Dict:
        """Get user-related metrics"""
        
        return {
            'total_users': self._count_users(),
            'users_reported_incidents': self._count_users_with_incidents(),
            'admin_users': self._count_admin_users(),
            'new_users_last_24h': self._count_new_users_last_days(1),
            'new_users_last_7d': self._count_new_users_last_days(7)
        }
    
    def _get_severity_distribution(self) -> Dict:
        """Get alerts distribution by severity"""
        
        severities = ['low', 'medium', 'high', 'critical']
        distribution = {}
        total = self._count_alerts()
        
        for severity in severities:
            count = self._count_alerts_by_severity(severity)
            distribution[severity] = {
                'count': count,
                'percentage': round((count / total * 100) if total > 0 else 0, 2)
            }
        
        return distribution
    
    def _get_incident_type_distribution(self) -> Dict:
        """Get alerts distribution by incident type"""
        
        query = """
            SELECT incident_type, COUNT(*) as count
            FROM alerts
            GROUP BY incident_type
            ORDER BY count DESC
        """
        results = self.db.fetch_all(query)
        
        distribution = {}
        total = self._count_alerts()
        
        for result in results:
            incident_type = result[0]
            count = result[1]
            distribution[incident_type] = {
                'count': count,
                'percentage': round((count / total * 100) if total > 0 else 0, 2)
            }
        
        return distribution
    
    def _get_recent_alerts(self, limit: int = 10) -> List[Dict]:
        """Get recent alerts"""
        
        query = """
            SELECT a.id, a.incident_type, a.location, a.severity, a.timestamp, a.status, u.name
            FROM alerts a
            JOIN users u ON a.user_id = u.id
            ORDER BY a.timestamp DESC
            LIMIT ?
        """
        results = self.db.fetch_all(query, (limit,))
        
        alerts = []
        for result in results:
            alert = {
                'id': result[0],
                'incident_type': result[1],
                'location': result[2],
                'severity': result[3],
                'timestamp': result[4],
                'status': result[5],
                'reported_by': result[6]
            }
            alerts.append(alert)
        
        return alerts
    
    def _get_top_locations(self, limit: int = 10) -> List[Dict]:
        """Get top locations with most alerts"""
        
        query = """
            SELECT location, COUNT(*) as count
            FROM alerts
            GROUP BY location
            ORDER BY count DESC
            LIMIT ?
        """
        results = self.db.fetch_all(query, (limit,))
        
        locations = []
        for result in results:
            location = {
                'location': result[0],
                'alert_count': result[1]
            }
            locations.append(location)
        
        return locations
    
    def _get_time_series_data(self, days: int = 7) -> Dict:
        """Get time series data for the last N days"""
        
        dates = {}
        for i in range(days):
            date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
            dates[date] = {'alerts': 0, 'notifications': 0}
        
        # Get alerts by date
        query = """
            SELECT DATE(timestamp) as date, COUNT(*) as count
            FROM alerts
            WHERE DATE(timestamp) >= DATE('now', '-' || ? || ' days')
            GROUP BY DATE(timestamp)
        """
        alert_results = self.db.fetch_all(query, (days,))
        
        for result in alert_results:
            date = result[0]
            count = result[1]
            if date in dates:
                dates[date]['alerts'] = count
        
        # Get notifications by date
        query = """
            SELECT DATE(sent_at) as date, COUNT(*) as count
            FROM notifications
            WHERE DATE(sent_at) >= DATE('now', '-' || ? || ' days')
            GROUP BY DATE(sent_at)
        """
        notif_results = self.db.fetch_all(query, (days,))
        
        for result in notif_results:
            date = result[0]
            count = result[1]
            if date in dates:
                dates[date]['notifications'] = count
        
        return dates
    
    def _get_notification_metrics(self) -> Dict:
        """Get notification-related metrics"""
        
        return {
            'total_notifications': self._count_notifications(),
            'unread_notifications': self._count_unread_notifications(),
            'read_notifications': self._count_read_notifications(),
            'notifications_last_24h': self._count_notifications_by_time_range(24)
        }
    
    # Helper methods
    def _count_users(self) -> int:
        query = "SELECT COUNT(*) FROM users"
        result = self.db.fetch_one(query)
        return result[0] if result else 0
    
    def _count_alerts(self) -> int:
        query = "SELECT COUNT(*) FROM alerts"
        result = self.db.fetch_one(query)
        return result[0] if result else 0
    
    def _count_active_alerts(self) -> int:
        query = "SELECT COUNT(*) FROM alerts WHERE status = 'active'"
        result = self.db.fetch_one(query)
        return result[0] if result else 0
    
    def _count_alerts_by_status(self, status: str) -> int:
        query = "SELECT COUNT(*) FROM alerts WHERE status = ?"
        result = self.db.fetch_one(query, (status,))
        return result[0] if result else 0
    
    def _count_alerts_by_severity(self, severity: str) -> int:
        query = "SELECT COUNT(*) FROM alerts WHERE severity = ?"
        result = self.db.fetch_one(query, (severity,))
        return result[0] if result else 0
    
    def _count_alerts_by_time_range(self, hours: int) -> int:
        query = """
            SELECT COUNT(*) FROM alerts 
            WHERE datetime(timestamp) > datetime('now', '-' || ? || ' hours')
        """
        result = self.db.fetch_one(query, (hours,))
        return result[0] if result else 0
    
    def _get_average_alerts_per_day(self) -> float:
        query = """
            SELECT CAST(COUNT(*) as FLOAT) / 
                   (MAX(JULIANDAY('now')) - MIN(JULIANDAY(timestamp)) + 1)
            FROM alerts
        """
        result = self.db.fetch_one(query)
        return round(result[0], 2) if result and result[0] else 0
    
    def _get_most_common_incident_type(self) -> str:
        query = """
            SELECT incident_type FROM alerts 
            GROUP BY incident_type 
            ORDER BY COUNT(*) DESC LIMIT 1
        """
        result = self.db.fetch_one(query)
        return result[0] if result else "Unknown"
    
    def _get_location_with_most_alerts(self) -> str:
        query = """
            SELECT location FROM alerts 
            GROUP BY location 
            ORDER BY COUNT(*) DESC LIMIT 1
        """
        result = self.db.fetch_one(query)
        return result[0] if result else "Unknown"
    
    def _count_users_with_incidents(self) -> int:
        query = "SELECT COUNT(DISTINCT user_id) FROM alerts"
        result = self.db.fetch_one(query)
        return result[0] if result else 0
    
    def _count_admin_users(self) -> int:
        query = "SELECT COUNT(*) FROM users WHERE is_admin = 1"
        result = self.db.fetch_one(query)
        return result[0] if result else 0
    
    def _count_new_users_last_days(self, days: int) -> int:
        query = """
            SELECT COUNT(*) FROM users 
            WHERE DATE(created_at) >= DATE('now', '-' || ? || ' days')
        """
        result = self.db.fetch_one(query, (days,))
        return result[0] if result else 0
    
    def _count_notifications(self) -> int:
        query = "SELECT COUNT(*) FROM notifications"
        result = self.db.fetch_one(query)
        return result[0] if result else 0
    
    def _count_unread_notifications(self) -> int:
        query = "SELECT COUNT(*) FROM notifications WHERE is_read = 0"
        result = self.db.fetch_one(query)
        return result[0] if result else 0
    
    def _count_read_notifications(self) -> int:
        query = "SELECT COUNT(*) FROM notifications WHERE is_read = 1"
        result = self.db.fetch_one(query)
        return result[0] if result else 0
    
    def _count_notifications_by_time_range(self, hours: int) -> int:
        query = """
            SELECT COUNT(*) FROM notifications 
            WHERE datetime(sent_at) > datetime('now', '-' || ? || ' hours')
        """
        result = self.db.fetch_one(query, (hours,))
        return result[0] if result else 0
    
    def export_analytics_json(self) -> str:
        """Export all analytics as JSON"""
        import json
        stats = self.get_dashboard_stats()
        return json.dumps(stats, indent=2, default=str)
