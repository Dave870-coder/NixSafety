"""Services package"""

from .user_service import UserService
from .alert_service import AlertService
from .notification_service import NotificationService
from .alarm_engine import AlarmEngine
from .realtime_monitor import RealtimeMonitorService
from .government_report_service import GovernmentReportService
from .voice_alert_service import VoiceAlertService
from .emergency_heatmap_service import EmergencyHeatmapService

# Optional imports with graceful fallback
try:
	from .external_device_service import ExternalDeviceService
except ImportError:
	ExternalDeviceService = None

__all__ = [
	'UserService',
	'AlertService',
	'NotificationService',
	'ExternalDeviceService',
	'AlarmEngine',
	'RealtimeMonitorService',
	'GovernmentReportService',
	'VoiceAlertService',
	'EmergencyHeatmapService',
]
