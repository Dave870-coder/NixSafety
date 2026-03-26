# Integration Code Patches

This file shows the EXACT code to add/modify for complete integration.

---

## Patch 1: services/__init__.py

**Current Issue**: New services not exported

**What to Do**: Add these imports to the top (after existing imports):

```python
from .voice_alert_service import VoiceAlertService
from .emergency_heatmap_service import EmergencyHeatmapService
```

**What to Do**: Add to `__all__` list:

```python
__all__ = [
    'AlertService',
    'NotificationService',
    'UserService',
    'AnalyticsService',
    'RealTimeMonitor',
    'AlarmEngine',
    'GeolocationService',
    'ExternalDeviceService',
    'CommunicationService',
    'GovernmentReportService',
    'NotificationEngine',
    'BackgroundTasks',
    'VoiceAlertService',              #  NEW
    'EmergencyHeatmapService',         #  NEW
]
```

**File to Edit**: `/services/__init__.py`

---

## Patch 2: app.py - Add Imports

**Location**: Top of file after existing imports (around line 1-15)

**Add**:
```python
from services import VoiceAlertService, EmergencyHeatmapService
from ui.emergency_heatmap_ui import EmergencyHeatmapUI
```

**File to Edit**: `/app.py`

---

## Patch 3: app.py - Initialize Services


**Add**:
```python
# Initialize new emergency feature services
self.voice_alert_service = VoiceAlertService()
self.emergency_heatmap_service = EmergencyHeatmapService()
self.heatmap_ui = EmergencyHeatmapUI()
)
self.speaker_autoconnect.enable_auto_connect()
```

**File to Edit**: `/app.py`

---

## Patch 4: dashboard_ui.py - Add Heatmap Panel

**Location**: `_create_government_advanced_panel()` method

**Current Code** (example):
```python
def _create_government_advanced_panel(self):
    advanced_frame = ttk.Frame(self.government_tab)
    
    # ... existing panels ...
    
    return advanced_frame
```

**Add Before Return**:
```python
        # Emergency Heatmap Panel
        heatmap_frame = ttk.LabelFrame(advanced_frame, text=" Emergency Heatmap", padding=10)
        heatmap_frame.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        
        self.heatmap_panel = self.heatmap_ui.create_heatmap_panel(
            parent=heatmap_frame,
            alert_service=self.alert_service,
            heatmap_service=self.heatmap_service,
            geolocation_service=self.geolocation_service
        )
        self.heatmap_panel.pack(fill='both', expand=True)
```

**File to Edit**: `/ui/dashboard_ui.py`

---

## Patch 5A: app.py - Voice Alert Hook (Option A: In _start_global_alarm)

**Location**: In `EmergencyAlertApp._start_global_alarm()` method

**Current Code** (example):
```python
def _start_global_alarm(self):
    """ Start emergency alarm across all platforms """
    try:
        if self.using_voice:
            self.alarm_engine.start_alarm(reason=self.alarm_reason)
        # ... rest of method
```

**Add After Alarm Start**:
```python
        # Play voice alert through speakers
        try:
            self.voice_alert_service.speak_predefined('evacuation', is_async=True)
        except Exception as e:
            print(f"Voice alert error: {e}")
```

**File to Edit**: `/app.py`

---

## Patch 5B: alarm_engine.py - Voice Alert Hook (Option B: In start_alarm)

**Alternative Location**: In `AlarmEngine.start_alarm()` method in `/services/alarm_engine.py`

**Current Code** (around line 100):
```python
def start_alarm(self, reason="", **kwargs):
    """ Start the alarm siren on all channels """
    try:
        # ... existing audio generation and broadcast ...
```

**Add**:
```python
        # Trigger voice alert if available
        if hasattr(self, 'voice_alert_service') and self.voice_alert_service:
            try:
                self.voice_alert_service.speak_predefined('evacuation', is_async=True)
            except Exception as e:
                print(f"Voice alert failed: {e}")
```

**File to Edit**: `/services/alarm_engine.py`

---



**Current Code** (example):
```python
def broadcast_alarm_started(self, reason="", severity="HIGH", **kwargs):
    try:
        # ... setup code ...
        
        self._broadcast_payload_with_priority(payload, priority='CRITICAL')
```

**Add BEFORE broadcast**:
```python
        if hasattr(self, 'speaker_autoconnect') and self.speaker_autoconnect:
            try:
                connected, msg = self.speaker_autoconnect.scan_and_connect_speakers(max_speakers=3)
                print(f"[SPEAKER] Connected: {msg}")
            except Exception as e:
                print(f"[SPEAKER] Connection failed: {e}")
```


---



**Add**:
```python
```

This makes the speaker auto-connect trigger automatically when broadcast happens.

**File to Edit**: `/app.py`

---

## Complete Integration Example (All-In-One)

Here's what the alarm trigger flow looks like with all three features:

```python
# In app.py _start_global_alarm() method:

def _start_global_alarm(self):
    try:
        # 1. Calculate and display emergency heatmap
        print("[HEATMAP] Updating emergency incident density map...")
        active_alerts = self.alert_service.get_alerts(status='active')
        heatmap = self.emergency_heatmap_service.process_alerts_for_heatmap(active_alerts)
        print(f"[HEATMAP] Identified {len(heatmap['hotspots'])} critical hotspots")
        
        connected_count, msg = self.speaker_autoconnect.scan_and_connect_speakers(max_speakers=3)
        print(f"[SPEAKER] {msg}")
        
        # 3. Play voice alert through speakers
        print("[VOICE] Broadcasting emergency voice announcement...")
        self.voice_alert_service.speak_predefined('evacuation', is_async=True)
        
        # 4. Send siren to phone receivers (existing functionality)
        print("[SIREN] Sending alarm signal to all devices...")
        if self.using_voice:
            self.alarm_engine.start_alarm(reason=self.alarm_reason, loudness='ultra_loud')
        
        print("[ALARM]  Comprehensive emergency alert activated!")
        
    except Exception as e:
        print(f"[ERROR] Emergency alert failed: {e}")
        traceback.print_exc()
```

---

## Testing Each Patch

After applying each patch, test:

### Test 1: imports
```bash
python -c "from services import VoiceAlertService, EmergencyHeatmapService; print(' Imports OK')"
```

### Test 2: app startup
```bash
python app.py
# Should load without errors
# Close immediately with Ctrl+C
```

### Test 3: heatmap visualization
```bash
# Open dashboard in app.py
# Check if heatmap panel appears in Government Security tab
```

### Test 4: voice alert
```bash
# Click emergency button
# Should hear voice announcement: "Emergency! Evacuate now!"
```

### Test 5: speaker detection
```bash
# Check console for [SPEAKER] messages
# Should show scan results
```

### Test 6: full validation
```bash
python test_new_features.py
```

---

## Files to Edit Summary

| File | Changes | Lines | Time |
|------|---------|-------|------|
| `services/__init__.py` | Add 2 imports + 2 to __all__ | 4 | 1 min |
| `app.py` | Add 3 imports | 3 | 0.5 min |
| `app.py` | Add 6 lines init | 6 | 1 min |
| `dashboard_ui.py` | Add heatmap panel | 8 | 2 min |
| `app.py` | Add voice alert hook | 4 | 1 min |
| **TOTAL** | | **30 lines** | **~7 min** |

---

## All Features Enabled

Once all patches applied:

 Emergency Heatmap - Real-time density visualization
 Voice Alert - Text-to-speech announcements  

---


