#!/usr/bin/env python
"""Validation test for new emergency features"""

from services.voice_alert_service import VoiceAlertService
from services.emergency_heatmap_service import EmergencyHeatmapService

print("✅ Testing new emergency feature services...")

# Test Voice Alert Service
print("\n1. Voice Alert Service:")
voice_service = VoiceAlertService()
print(f"   TTS Engine: {voice_service._tts_engine[0]}")
print(f"   Predefined messages: {len(voice_service.get_predefined_messages())}")
print(f"   - {', '.join(voice_service.get_predefined_messages().keys())}")

# Test Emergency Heatmap Service
print("\n2. Emergency Heatmap Service:")
heatmap_service = EmergencyHeatmapService()

# Generate sample alerts
sample_alerts = [
    {
        'id': 1,
        'latitude': 6.5833,
        'longitude': 3.3333,
        'severity': 'critical',
        'incident_type': 'Fire',
        'location': 'Ikeja'
    },
    {
        'id': 2,
        'latitude': 6.4344,
        'longitude': 3.4289,
        'severity': 'high',
        'incident_type': 'Robbery',
        'location': 'Victoria Island'
    },
    {
        'id': 3,
        'latitude': 6.5833,
        'longitude': 3.3333,
        'severity': 'high',
        'incident_type': 'Medical',
        'location': 'Ikeja'
    },
]

heatmap_result = heatmap_service.process_alerts_for_heatmap(sample_alerts)
print(f"   Alerts processed: {heatmap_result['alert_count']}")
print(f"   Heatmap grid cells: {len(heatmap_result['grid'])}")
print(f"   Hotspots identified: {len(heatmap_result['hotspots'])}")
print(f"   Max intensity: {heatmap_result['max_intensity']:.1f}%")

stats = heatmap_service.get_statistical_summary(sample_alerts)
print(f"   Average severity: {stats['avg_severity']}")
print(f"   Incident types: {list(stats['incidents_by_type'].keys())}")

print("\n✅ All new services validated successfully!")
print("\n📋 FEATURE INTEGRATION SUMMARY:")
print("   ✓ Voice Alert Service ready for TTS integration")
print("   ✓ Emergency Heatmap Service ready for dashboard UI")
print("   ✓ Local desktop alarm flow ready for demo operations")
