"""
External Device & Alarm Integration Service
Interfaces with external devices (phones, alarm systems, sirens) for emergency alerts
"""

import requests
import json
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime
from database import DatabaseManager


class ExternalDeviceService:
    """Service for integrating with external alarm systems and devices"""
    
    # Supported device types
    DEVICE_TYPES = {
        'phone_call': 'Voice call to phone',
        'sms': 'SMS text message',
        'siren': 'Physical siren/speaker',
        'smart_home': 'Smart home automation',
        'iot_device': 'IoT alarm device',
        'webhook': 'HTTP webhook endpoint',
        'email_alert': 'Email notification',
        'push_notification': 'Mobile push notification'
    }
    
    # Severity alarm mappings
    ALARM_LEVELS = {
        'critical': {
            'frequency_hz': 1000,
            'duration_seconds': 60,
            'repeat_count': 10,
            'call_duration': 120,
            'priority': 1
        },
        'high': {
            'frequency_hz': 800,
            'duration_seconds': 45,
            'repeat_count': 5,
            'call_duration': 60,
            'priority': 2
        },
        'medium': {
            'frequency_hz': 600,
            'duration_seconds': 30,
            'repeat_count': 3,
            'call_duration': 30,
            'priority': 3
        },
        'low': {
            'frequency_hz': 400,
            'duration_seconds': 15,
            'repeat_count': 1,
            'call_duration': 15,
            'priority': 4
        }
    }
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize external device service
        
        Args:
            db_manager: DatabaseManager instance
        """
        
        self.db = db_manager
        self.logger = logging.getLogger('external_devices')
        
        # Device registry - stores device configurations
        self.registered_devices = {}
        self._load_registered_devices()
    
    def trigger_alarm(self, alert_data: Dict, severity: str = 'high') -> Dict:
        """
        Trigger alarm on all registered external devices
        
        Args:
            alert_data: Alert information (incident_type, location, description)
            severity: Alert severity level (critical/high/medium/low)
            
        Returns:
            Dictionary with alarm trigger results
        """
        
        result = {
            'success': False,
            'alert_time': datetime.now().isoformat(),
            'devices_triggered': [],
            'devices_failed': [],
            'total_devices': 0,
            'details': {}
        }
        
        if not self.registered_devices:
            self.logger.warning("No external devices registered")
            result['message'] = "No external devices configured"
            return result
        
        result['total_devices'] = len(self.registered_devices)
        alarm_config = self.ALARM_LEVELS.get(severity, self.ALARM_LEVELS['high'])
        
        # Trigger alarm on each device
        for device_id, device_config in self.registered_devices.items():
            try:
                device_type = device_config.get('type')
                
                if device_type == 'siren':
                    success = self._trigger_siren(device_config, alarm_config, alert_data)
                elif device_type == 'phone_call':
                    success = self._trigger_phone_call(device_config, alert_data, severity)
                elif device_type == 'sms':
                    success = self._trigger_sms(device_config, alert_data)
                elif device_type == 'smart_home':
                    success = self._trigger_smart_home(device_config, alert_data)
                elif device_type == 'iot_device':
                    success = self._trigger_iot_device(device_config, alarm_config)
                elif device_type == 'webhook':
                    success = self._trigger_webhook(device_config, alert_data)
                elif device_type == 'push_notification':
                    success = self._trigger_push(device_config, alert_data)
                else:
                    success = False
                
                if success:
                    result['devices_triggered'].append(device_id)
                    result['details'][device_id] = {'status': 'triggered', 'type': device_type}
                    self.logger.info(f"Alarm triggered on {device_type}: {device_id}")
                else:
                    result['devices_failed'].append(device_id)
                    result['details'][device_id] = {'status': 'failed', 'type': device_type}
            
            except Exception as e:
                result['devices_failed'].append(device_id)
                result['details'][device_id] = {'status': 'error', 'error': str(e)}
                self.logger.error(f"Error triggering alarm on {device_id}: {str(e)}")
        
        result['success'] = len(result['devices_triggered']) > 0
        result['message'] = f"Alarm triggered on {len(result['devices_triggered'])}/{result['total_devices']} devices"
        
        # Log alarm event to database
        self._log_alarm_event(alert_data, result)
        
        return result
    
    def register_device(self, device_id: str, device_type: str,
                       config: Dict) -> Tuple[bool, str]:
        """
        Register a new external device
        
        Args:
            device_id: Unique device identifier
            device_type: Type from DEVICE_TYPES
            config: Device configuration (IP, port, API key, phone number, etc.)
            
        Returns:
            Tuple of (success, message)
        """
        
        if device_type not in self.DEVICE_TYPES:
            return False, f"Unknown device type: {device_type}"
        
        if not self._validate_device_config(device_type, config):
            return False, f"Invalid configuration for {device_type}"
        
        self.registered_devices[device_id] = {
            'type': device_type,
            'config': config,
            'registered_at': datetime.now().isoformat(),
            'is_active': True
        }
        
        # Save to database
        self._save_device_to_db(device_id, device_type, config)
        
        self.logger.info(f"Device registered: {device_id} ({device_type})")
        return True, f"Device {device_id} registered successfully"
    
    def get_registered_devices(self) -> List[Dict]:
        """Get list of all registered external devices"""
        
        devices_list = []
        for device_id, device_info in self.registered_devices.items():
            devices_list.append({
                'device_id': device_id,
                'type': device_info['type'],
                'is_active': device_info.get('is_active', True),
                'registered_at': device_info.get('registered_at'),
                'config': {k: v for k, v in device_info['config'].items() if k not in ['api_key', 'password']}
            })
        
        return devices_list
    
    def remove_device(self, device_id: str) -> Tuple[bool, str]:
        """Remove a registered device"""
        
        if device_id not in self.registered_devices:
            return False, f"Device {device_id} not found"
        
        del self.registered_devices[device_id]
        self._delete_device_from_db(device_id)
        
        self.logger.info(f"Device removed: {device_id}")
        return True, f"Device {device_id} removed successfully"
    
    def test_device(self, device_id: str) -> Tuple[bool, str]:
        """Test a device connection"""
        
        if device_id not in self.registered_devices:
            return False, f"Device {device_id} not found"
        
        device_config = self.registered_devices[device_id]
        device_type = device_config['type']
        
        try:
            if device_type == 'siren':
                # Send test signal
                success = self._trigger_siren(device_config, self.ALARM_LEVELS['low'], 
                    {'incident_type': 'Test', 'location': 'Test', 'description': 'Connection test'})
            elif device_type == 'phone_call':
                return True, "Call device configured (manual test required)"
            elif device_type == 'webhook':
                success = self._trigger_webhook(device_config, {'test': True})
            elif device_type == 'iot_device':
                success = self._trigger_iot_device(device_config, self.ALARM_LEVELS['low'])
            else:
                return True, f"{device_type} device configured"
            
            if success:
                return True, f"Device {device_id} is responding"
            else:
                return False, f"Device {device_id} did not respond"
        
        except Exception as e:
            return False, f"Error testing device: {str(e)}"
    
    # ========================================================================
    # PRIVATE DEVICE TRIGGER METHODS
    # ========================================================================
    
    def _trigger_siren(self, device_config: Dict, alarm_config: Dict,
                      alert_data: Dict) -> bool:
        """Trigger physical siren/speaker"""
        
        try:
            # Example: HTTP POST to siren device
            # Device expected at http://<host>:<port>/alarm
            
            host = device_config['config'].get('host', 'localhost')
            port = device_config['config'].get('port', 8080)
            
            url = f"http://{host}:{port}/alarm"
            
            payload = {
                'frequency': alarm_config['frequency_hz'],
                'duration': alarm_config['duration_seconds'],
                'repeat': alarm_config['repeat_count'],
                'incident': alert_data.get('incident_type'),
                'location': alert_data.get('location'),
                'severity': alarm_config.get('priority')
            }
            
            # For testing/simulation: log instead of actual request
            self.logger.info(f"Siren alarm: {payload}")
            
            # Uncomment for real device:
            # response = requests.post(url, json=payload, timeout=5)
            # return response.status_code == 200
            
            return True
        
        except Exception as e:
            self.logger.error(f"Siren trigger error: {str(e)}")
            return False
    
    def _trigger_phone_call(self, device_config: Dict, alert_data: Dict,
                           severity: str) -> bool:
        """Trigger phone call to emergency number"""
        
        try:
            phone_number = device_config['config'].get('phone_number')
            provider = device_config['config'].get('provider', 'twilio')
            
            message = f"EMERGENCY ALERT: {alert_data.get('incident_type')} at {alert_data.get('location')}. Severity: {severity}"
            
            self.logger.info(f"Phone call to {phone_number}: {message}")
            
            # Integration points for real providers:
            if provider == 'twilio':
                # from twilio.rest import Client
                # client = Client(account_sid, auth_token)
                # call = client.calls.create(
                #     to=phone_number,
                #     from_=configured_number,
                #     url=callback_url
                # )
                pass
            elif provider == 'vonage':
                # Similar Vonage integration
                pass
            
            return True
        
        except Exception as e:
            self.logger.error(f"Phone call trigger error: {str(e)}")
            return False
    
    def _trigger_sms(self, device_config: Dict, alert_data: Dict) -> bool:
        """Send SMS to phone numbers"""
        
        try:
            phone_numbers = device_config['config'].get('phone_numbers', [])
            
            message = f"🚨 ALERT: {alert_data.get('incident_type')} at {alert_data.get('location')}. {alert_data.get('description')}"
            
            for phone in phone_numbers:
                self.logger.info(f"SMS to {phone}: {message}")
            
            # Integration with Twilio or other SMS provider
            # from twilio.rest import Client
            # client = Client(account_sid, auth_token)
            # for phone in phone_numbers:
            #     client.messages.create(body=message, from_=sender, to=phone)
            
            return True
        
        except Exception as e:
            self.logger.error(f"SMS trigger error: {str(e)}")
            return False
    
    def _trigger_smart_home(self, device_config: Dict, alert_data: Dict) -> bool:
        """Trigger smart home actions (lights, speakers, etc.)"""
        
        try:
            hub_type = device_config['config'].get('hub_type', 'generic')  # alexa, google_home, hubitat, etc.
            actions = device_config['config'].get('actions', [])
            
            self.logger.info(f"Smart home {hub_type} actions: {actions}")
            
            # Example actions:
            # - Turn on lights (all red)
            # - Play siren sound
            # - Send notification to all devices
            # - Start video recording
            
            if 'siren' in actions:
                self.logger.info("Playing siren sound on smart speakers")
            
            if 'lights' in actions:
                self.logger.info("Turning on lights (red color)")
            
            if 'lock' in actions:
                self.logger.info("Locking doors")
            
            return True
        
        except Exception as e:
            self.logger.error(f"Smart home trigger error: {str(e)}")
            return False
    
    def _trigger_iot_device(self, device_config: Dict, alarm_config: Dict) -> bool:
        """Trigger IoT alarm device"""
        
        try:
            device_api = device_config['config'].get('api_endpoint')
            api_key = device_config['config'].get('api_key')
            
            headers = {'Authorization': f'Bearer {api_key}'} if api_key else {}
            
            payload = {
                'action': 'activate_alarm',
                'frequency': alarm_config['frequency_hz'],
                'duration': alarm_config['duration_seconds']
            }
            
            self.logger.info(f"IoT device alarm: {payload}")
            
            # Uncomment for real devices:
            # response = requests.post(device_api, json=payload, headers=headers, timeout=5)
            # return response.status_code == 200
            
            return True
        
        except Exception as e:
            self.logger.error(f"IoT device trigger error: {str(e)}")
            return False
    
    def _trigger_webhook(self, device_config: Dict, alert_data: Dict) -> bool:
        """Trigger custom webhook endpoint"""
        
        try:
            webhook_url = device_config['config'].get('url')
            
            payload = {
                'event': 'emergency_alert',
                'timestamp': datetime.now().isoformat(),
                'alert': alert_data
            }
            
            self.logger.info(f"Webhook POST to {webhook_url}")
            
            # Uncomment for real webhooks:
            # response = requests.post(webhook_url, json=payload, timeout=5)
            # return response.status_code in [200, 201, 202]
            
            return True
        
        except Exception as e:
            self.logger.error(f"Webhook trigger error: {str(e)}")
            return False
    
    def _trigger_push(self, device_config: Dict, alert_data: Dict) -> bool:
        """Send push notification to mobile devices"""
        
        try:
            device_tokens = device_config['config'].get('device_tokens', [])
            
            message = f"🚨 {alert_data.get('incident_type')} at {alert_data.get('location')}"
            
            self.logger.info(f"Push notification to {len(device_tokens)} devices: {message}")
            
            # Integration with FCM, APNs, etc.
            # for token in device_tokens:
            #     send_push_notification(token, message)
            
            return True
        
        except Exception as e:
            self.logger.error(f"Push notification error: {str(e)}")
            return False
    
    # ========================================================================
    # HELPER METHODS
    # ========================================================================
    
    def _validate_device_config(self, device_type: str, config: Dict) -> bool:
        """Validate device configuration"""
        
        required_fields = {
            'siren': ['host', 'port'],
            'phone_call': ['phone_number', 'provider'],
            'sms': ['phone_numbers'],
            'smart_home': ['hub_type'],
            'iot_device': ['api_endpoint'],
            'webhook': ['url'],
            'push_notification': ['device_tokens']
        }
        
        required = required_fields.get(device_type, [])
        
        for field in required:
            if field not in config:
                self.logger.error(f"Missing required field: {field}")
                return False
        
        return True
    
    def _load_registered_devices(self):
        """Load registered devices from database"""
        
        try:
            # Ensure table exists before initial read to avoid startup noise/errors.
            create_table = """
                CREATE TABLE IF NOT EXISTS registered_devices (
                    device_id TEXT PRIMARY KEY,
                    device_type TEXT NOT NULL,
                    config TEXT NOT NULL,
                    is_active BOOLEAN DEFAULT 1,
                    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            self.db.execute_query(create_table)

            query = """
                SELECT device_id, device_type, config
                FROM registered_devices
                WHERE is_active = 1
            """
            
            results = self.db.fetch_all(query)
            
            if results:
                for device_id, device_type, config_json in results:
                    self.registered_devices[device_id] = {
                        'type': device_type,
                        'config': json.loads(config_json),
                        'is_active': True
                    }
                
                self.logger.info(f"Loaded {len(self.registered_devices)} registered devices")
        
        except Exception as e:
            self.logger.warning(f"Could not load devices from database: {str(e)}")
    
    def _save_device_to_db(self, device_id: str, device_type: str, config: Dict):
        """Save device registration to database"""
        
        try:
            # Create table if not exists
            create_table = """
                CREATE TABLE IF NOT EXISTS registered_devices (
                    device_id TEXT PRIMARY KEY,
                    device_type TEXT NOT NULL,
                    config TEXT NOT NULL,
                    is_active BOOLEAN DEFAULT 1,
                    registered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            
            self.db.execute_query(create_table)
            
            insert_query = """
                INSERT OR REPLACE INTO registered_devices
                (device_id, device_type, config, is_active)
                VALUES (?, ?, ?, 1)
            """
            
            self.db.execute_query(insert_query, (device_id, device_type, json.dumps(config)))
        
        except Exception as e:
            self.logger.error(f"Database save error: {str(e)}")
    
    def _delete_device_from_db(self, device_id: str):
        """Delete device from database"""
        
        try:
            query = "DELETE FROM registered_devices WHERE device_id = ?"
            self.db.execute_query(query, (device_id,))
        except Exception as e:
            self.logger.error(f"Database delete error: {str(e)}")
    
    def _log_alarm_event(self, alert_data: Dict, result: Dict):
        """Log alarm event to database"""
        
        try:
            create_table = """
                CREATE TABLE IF NOT EXISTS alarm_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    incident_type TEXT,
                    location TEXT,
                    devices_triggered INTEGER,
                    devices_failed INTEGER,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            
            self.db.execute_query(create_table)
            
            insert_query = """
                INSERT INTO alarm_events
                (incident_type, location, devices_triggered, devices_failed)
                VALUES (?, ?, ?, ?)
            """
            
            self.db.execute_query(insert_query, (
                alert_data.get('incident_type'),
                alert_data.get('location'),
                len(result['devices_triggered']),
                len(result['devices_failed'])
            ))
        
        except Exception as e:
            self.logger.error(f"Alarm logging error: {str(e)}")
