"""
Demo Data Generator
Creates sample data for testing the Emergency Alert System
"""

from database import DatabaseManager
from services import UserService, AlertService, NotificationService
from models import IncidentType
import random
from datetime import datetime, timedelta


def generate_demo_users(user_service: UserService, count: int = 5):
    """Generate demo users"""
    
    demo_users = [
        {
            'name': 'John Smith',
            'email': 'john.smith@email.com',
            'phone': '+1234567890',
            'location': 'Downtown District',
            'password': 'password123'
        },
        {
            'name': 'Maria Garcia',
            'email': 'maria.garcia@email.com',
            'phone': '+1234567891',
            'location': 'Riverside Area',
            'password': 'password123'
        },
        {
            'name': 'Ahmed Hassan',
            'email': 'ahmed.hassan@email.com',
            'phone': '+1234567892',
            'location': 'Central Hub',
            'password': 'password123'
        },
        {
            'name': 'Sarah Williams',
            'email': 'sarah.williams@email.com',
            'phone': '+1234567893',
            'location': 'North Park',
            'password': 'password123'
        },
        {
            'name': 'David Chen',
            'email': 'david.chen@email.com',
            'phone': '+1234567894',
            'location': 'East Side',
            'password': 'password123'
        },
    ]
    
    print("\n📝 Generating demo users...")
    for user_data in demo_users:
        success, message = user_service.register_user(
            name=user_data['name'],
            email=user_data['email'],
            phone=user_data['phone'],
            location=user_data['location'],
            password=user_data['password']
        )
        if success:
            print(f"  ✓ {user_data['name']}")
        else:
            print(f"  ℹ️ {user_data['name']} - {message}")


def generate_demo_alerts(alert_service: AlertService, user_service: UserService, 
                        count: int = 15):
    """Generate demo incident alerts"""
    
    print("\n🚨 Generating demo alerts...")
    
    users = user_service.get_all_users()
    if not users:
        print("  ✗ No users available to report incidents")
        return
    
    incident_types = [e.value for e in IncidentType]
    locations = [
        'Downtown District',
        'Riverside Area',
        'Central Hub',
        'North Park',
        'East Side',
        'West Square',
        'Harbor Front',
        'Industrial Zone',
        'University Campus',
        'Shopping Center'
    ]
    
    severities = ['low', 'medium', 'high', 'critical']
    
    descriptions = [
        'Small fire in building basement, under control',
        'Multi-vehicle accident on main highway',
        'Reports of attempted robbery at local store',
        'Person experiencing chest pain, requesting medical help',
        'Flash flooding in residential area',
        'Suspicious package reported near station',
        'Large crowd gathering, potential conflict',
        'Power lines down in multiple blocks',
        'Gas leak detected in apartment complex',
        'Traffic accident blocking main intersection',
        'Person stuck in elevator',
        'Water main rupture causing flooding',
        'Vehicle fire on bridge',
        'Multiple alarms triggered in building',
        'Hazardous material spill near warehouse',
    ]
    
    for i in range(count):
        user = random.choice(users)
        incident_type = random.choice(incident_types)
        location = random.choice(locations)
        severity = random.choice(severities)
        description = random.choice(descriptions)
        
        # Random coordinates (simplified)
        latitude = round(40.7128 + random.uniform(-0.1, 0.1), 4)
        longitude = round(-74.0060 + random.uniform(-0.1, 0.1), 4)
        
        success, message, alert_id = alert_service.report_incident(
            user_id=user.id,
            incident_type=incident_type,
            description=description,
            location=location,
            latitude=latitude,
            longitude=longitude,
            severity=severity
        )
        
        if success:
            print(f"  ✓ Alert #{alert_id}: {incident_type} at {location}")


def generate_demo_notifications(notification_service: NotificationService,
                               alert_service: AlertService,
                               user_service: UserService):
    """Generate demo notifications"""
    
    print("\n🔔 Generating demo notifications...")
    
    alerts = alert_service.get_all_alerts()
    users = user_service.get_all_users()
    
    if not alerts or not users:
        print("  ✗ No alerts or users available")
        return
    
    # Send notifications for each alert
    for alert in alerts[:5]:  # Just for first 5 alerts
        alert_msg = f"⚠️ Alert: {alert.incident_type} reported at {alert.location}"
        
        notif_count, notif_msg = notification_service.send_notifications_for_alert(
            alert_id=alert.id,
            alert_user_id=alert.user_id,
            alert_message=alert_msg,
            exclude_user_id=True
        )
        
        print(f"  ✓ Alert #{alert.id}: {notif_count} notifications sent")


def print_demo_summary(user_service: UserService, 
                      alert_service: AlertService,
                      notification_service: NotificationService):
    """Print summary of demo data"""
    
    print("\n" + "="*60)
    print("📊 DEMO DATA SUMMARY")
    print("="*60)
    
    total_users = user_service.get_user_count()
    total_alerts = alert_service.get_alert_count()
    
    print(f"\n✓ Total Users: {total_users}")
    print(f"✓ Total Active Alerts: {total_alerts}")
    
    # Recent alerts
    recent = alert_service.get_recent_alerts(24)
    print(f"✓ Alerts in last 24 hours: {len(recent)}")
    
    # Most common incident
    most_common = alert_service.get_most_common_incident_type()
    print(f"✓ Most common incident: {most_common}")
    
    # Severity distribution
    alerts = alert_service.get_all_alerts()
    if alerts:
        from collections import Counter
        severity_counts = Counter(a.severity for a in alerts)
        print(f"\n✓ Alerts by severity:")
        for severity in ['low', 'medium', 'high', 'critical']:
            count = severity_counts.get(severity, 0)
            if count > 0:
                print(f"    {severity.upper()}: {count}")
    
    print("\n" + "="*60)
    print("✅ Demo data generated successfully!")
    print("="*60 + "\n")


def main():
    """Generate all demo data"""
    
    print("\n🚀 Starting Emergency Alert System Demo Data Generator...")
    
    # Initialize database and services
    db = DatabaseManager()
    user_service = UserService(db)
    alert_service = AlertService(db)
    notification_service = NotificationService(db)
    
    try:
        # Generate demo data
        generate_demo_users(user_service)
        generate_demo_alerts(alert_service, user_service, count=15)
        generate_demo_notifications(notification_service, alert_service, user_service)
        
        # Print summary
        print_demo_summary(user_service, alert_service, notification_service)
        
        print("💡 Test Credentials:")
        print("   Email: john.smith@email.com")
        print("   Password: password123")
        print("\n   You can now run: python app.py")
        
    except Exception as e:
        print(f"\n✗ Error during demo data generation: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
