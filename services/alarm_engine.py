"""
Alarm Engine Service
Local alarm playback, popup notifications, and alarm log persistence
"""

from __future__ import annotations

import math
import threading
import time
from array import array
from datetime import datetime
from io import BytesIO
from typing import Callable, Optional
import wave

from database import DatabaseManager


class AlarmEngine:
    """Handles local machine alarm playback and audit logs."""

    ALARM_PROFILES = {
        'ultra_loud_danger': {
            'label': 'Ultra Loud Danger Siren',
            'description': 'Maximum volume siren for critical danger situations - extremely loud and urgent.',
            'windows_duration': 4.2,
            'beeps': [1500, 2100, 1200, 2200, 1500, 2400, 1300, 2400, 1600, 2300, 1600, 2300, 1700, 2500],
            'beep_ms': 90,
            'pause_s': 0.08,
        },
        'aggressive_yelp': {
            'label': 'Aggressive Yelp',
            'description': 'Fast urgent yelp with sharp contrast and high attention grab.',
            'windows_duration': 2.4,
            'beeps': [760, 980, 1240, 1520, 1760, 1520, 1240, 980, 2050, 1040, 2050, 1040],
            'beep_ms': 95,
            'pause_s': 0.22,
        },
        'long_wail': {
            'label': 'Long Wail',
            'description': 'Extended up-sweep and down-sweep for wide-area warning.',
            'windows_duration': 3.0,
            'beeps': [640, 760, 880, 1000, 1120, 1240, 1360, 1480, 1360, 1240, 1120, 1000, 880, 760],
            'beep_ms': 130,
            'pause_s': 0.36,
        },
        'slow_cadence': {
            'label': 'Slow Cadence',
            'description': 'Deliberate slower cadence for command signals and indoor facilities.',
            'windows_duration': 2.8,
            'beeps': [720, 980, 1320, 980, 720, 1680, 1060, 1680],
            'beep_ms': 170,
            'pause_s': 0.46,
        },
        'classic': {
            'label': 'Classic Siren',
            'description': 'Balanced classic emergency profile compatible with older speakers.',
            'windows_duration': 2.2,
            'beeps': [760, 940, 1180, 1420, 1600, 1420, 1180, 940, 1900, 980, 1900, 980],
            'beep_ms': 120,
            'pause_s': 0.3,
        },
    }

    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager
        self._alarm_active = False
        self._alarm_thread = None
        self._lock = threading.Lock()
        self._alarm_profile = 'ultra_loud_danger'
        self._ensure_alarm_logs_table()
        self._ensure_alarm_control_table()

    def get_available_alarm_profiles(self) -> list[dict[str, str]]:
        profiles: list[dict[str, str]] = []
        for key, cfg in self.ALARM_PROFILES.items():
            profiles.append(
                {
                    'key': key,
                    'label': str(cfg.get('label') or key),
                    'description': str(cfg.get('description') or ''),
                }
            )
        return profiles

    def get_alarm_profile(self) -> str:
        return self._alarm_profile

    def set_alarm_profile(self, profile_key: str) -> tuple[bool, str]:
        normalized = str(profile_key or '').strip().lower()
        if normalized not in self.ALARM_PROFILES:
            return False, f'Unsupported alarm profile: {profile_key}'

        with self._lock:
            self._alarm_profile = normalized

        label = self.ALARM_PROFILES[normalized].get('label') or normalized
        return True, f'Alarm profile set to {label}'

    def _ensure_alarm_logs_table(self):
        self.db.execute_query(
            """
            CREATE TABLE IF NOT EXISTS alarm_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_id INTEGER NOT NULL,
                triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                alarm_type TEXT NOT NULL,
                severity TEXT,
                details TEXT,
                FOREIGN KEY (alert_id) REFERENCES alerts(id)
            )
            """
        )

    def _ensure_alarm_control_table(self):
        self.db.execute_query(
            """
            CREATE TABLE IF NOT EXISTS alarm_control (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                alarm_active INTEGER DEFAULT 0,
                alert_id INTEGER,
                severity TEXT DEFAULT 'critical',
                source TEXT DEFAULT 'manual',
                reason TEXT,
                requested_by INTEGER,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                version INTEGER DEFAULT 0,
                FOREIGN KEY (alert_id) REFERENCES alerts(id),
                FOREIGN KEY (requested_by) REFERENCES users(id)
            )
            """
        )
        self.db.execute_query(
            """
            INSERT OR IGNORE INTO alarm_control
            (id, alarm_active, severity, source, reason, requested_by, version)
            VALUES (1, 0, 'critical', 'system', 'Initialized by alarm engine', NULL, 0)
            """
        )

    def trigger_for_alert(
        self,
        alert,
        alarm_type: str = "local",
        popup_callback: Optional[Callable[[str, str], None]] = None,
        duration_seconds: int = 8,
    ) -> None:
        """Trigger alarm behavior based on severity policy."""
        severity = (alert.severity or "medium").lower()

        if severity in {"low"}:
            self._log_alarm(alert.id, "silent", severity, "Low severity logged without audible alarm")
            if popup_callback:
                popup_callback("Low Severity Logged", f"Alert #{alert.id} logged silently at {alert.location}.")
            return

        if severity in {"medium"}:
            self._log_alarm(alert.id, "notification", severity, "Medium severity notification only")
            if popup_callback:
                popup_callback(
                    "Verified Medium Alert",
                    f"Verified incident at {alert.location}. Notification issued, no loud alarm."
                )
            return

        # High/Critical -> audible alarm + popup
        title = "EMERGENCY ALERT"
        message = (
            f"{alert.incident_type} verified at {alert.location}\n"
            f"Severity: {severity.upper()}\n"
            f"Take action immediately."
        )

        self._log_alarm(alert.id, alarm_type, severity, "Audible alarm triggered")

        if popup_callback:
            popup_callback(title, message)

        self.start_alarm(duration_seconds=duration_seconds)

    def start_alarm(self, duration_seconds: Optional[int] = 8):
        with self._lock:
            if self._alarm_active:
                return
            self._alarm_active = True

        self._alarm_thread = threading.Thread(
            target=self._alarm_loop,
            args=(duration_seconds,),
            daemon=True,
        )
        self._alarm_thread.start()

    def stop_alarm(self):
        with self._lock:
            self._alarm_active = False

    def _alarm_loop(self, duration_seconds: Optional[int]):
        end_time = None if duration_seconds is None else time.time() + max(2, duration_seconds)
        while end_time is None or time.time() < end_time:
            with self._lock:
                if not self._alarm_active:
                    break

            self._play_beep_pattern()

            profile_cfg = self.ALARM_PROFILES.get(self._alarm_profile, self.ALARM_PROFILES['classic'])
            time.sleep(float(profile_cfg.get('pause_s', 0.3)))

        with self._lock:
            self._alarm_active = False

    def _play_beep_pattern(self):
        profile_cfg = self.ALARM_PROFILES.get(self._alarm_profile, self.ALARM_PROFILES['classic'])
        profile_key = self._alarm_profile if self._alarm_profile in self.ALARM_PROFILES else 'classic'

        # Preferred profile: synthesized emergency siren (wail + yelp) on Windows.
        if AlarmEngine._play_windows_emergency_siren(
            profile_key=profile_key,
            duration_seconds=float(profile_cfg.get('windows_duration', 2.2)),
        ):
            return

        try:
            import winsound

            freqs = profile_cfg.get('beeps') or self.ALARM_PROFILES['classic']['beeps']
            beep_ms = int(profile_cfg.get('beep_ms', 120) or 120)
            for freq in freqs:
                winsound.Beep(int(freq), beep_ms)
            return
        except Exception:
            pass

        # Cross-platform fallback mirrors the same emergency rhythm.
        freqs = profile_cfg.get('beeps') or self.ALARM_PROFILES['classic']['beeps']
        tone_ms = int(profile_cfg.get('beep_ms', 120) or 120)
        for freq in freqs:
            if not AlarmEngine._play_simpleaudio_tone(freq_hz=int(freq), duration_ms=tone_ms):
                print("\a")

    @staticmethod
    def _play_windows_emergency_siren(profile_key: str = 'classic', duration_seconds: float = 2.2) -> bool:
        try:
            import winsound
        except Exception:
            return False

        try:
            pcm = AlarmEngine._build_siren_wav_bytes(profile_key=profile_key, duration_seconds=duration_seconds)
            winsound.PlaySound(pcm, winsound.SND_MEMORY | winsound.SND_SYNC)
            return True
        except Exception:
            return False

    @staticmethod
    def _build_siren_wav_bytes(profile_key: str = 'classic', duration_seconds: float = 2.2) -> bytes:
        sample_rate = 44100
        total_samples = max(1, int(sample_rate * max(0.5, duration_seconds)))
        # Maximum amplitude for ultra-loud danger situations; near-maximum for standard profiles
        amplitude = int(32767 * 0.995) if profile_key == 'ultra_loud_danger' else int(32767 * 0.98)

        buffer = array('h')
        for n in range(total_samples):
            t = n / sample_rate

            if profile_key == 'ultra_loud_danger':
                # Aggressive dual-tone siren with added harmonic energy for stronger perceived loudness.
                pulse = math.sin(2 * math.pi * 4.8 * t)
                base_freq = 1900 if pulse >= 0 else 1250
                sweep = 520 * abs(math.sin(math.pi * 3.6 * t))
                freq = base_freq + sweep

                fundamental = math.sin(2 * math.pi * freq * t)
                harmonic_2 = 0.42 * math.sin(2 * math.pi * (freq * 2.0) * t)
                harmonic_3 = 0.22 * math.sin(2 * math.pi * (freq * 3.0) * t)
                transient = 0.16 * math.sin(2 * math.pi * 38 * t)
                sample = int(amplitude * max(-1.0, min(1.0, (fundamental + harmonic_2 + harmonic_3 + transient) / 1.8)))
                buffer.append(sample)
                continue
            elif profile_key == 'aggressive_yelp':
                y = (t / max(0.2, duration_seconds)) * 6.5
                freq = 1300 + (850 * abs(math.sin(math.pi * y)))
            elif profile_key == 'long_wail':
                cycle = (t / max(0.5, duration_seconds))
                if cycle <= 0.5:
                    freq = 620 + (1060 * (cycle * 2))
                else:
                    freq = 1680 - (1060 * ((cycle - 0.5) * 2))
            elif profile_key == 'slow_cadence':
                pulse = math.sin(2 * math.pi * 2.2 * t)
                freq = 1480 if pulse >= 0 else 880
            else:
                # Classic mixed wail/yelp profile.
                if t < 0.9:
                    phase = t / 0.9
                    freq = 650 + (1000 * phase)
                elif t < 1.45:
                    y = (t - 0.9) / 0.55
                    freq = 1200 + (700 * abs(math.sin(math.pi * 4 * y)))
                else:
                    pulse = math.sin(2 * math.pi * 7 * (t - 1.45))
                    freq = 1450 if pulse >= 0 else 980

            sample = int(amplitude * math.sin(2 * math.pi * freq * t))
            buffer.append(sample)

        out = BytesIO()
        with wave.open(out, 'wb') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(buffer.tobytes())
        return out.getvalue()

    @staticmethod
    def _play_simpleaudio_tone(freq_hz: int, duration_ms: int) -> bool:
        try:
            import simpleaudio as sa  # pyright: ignore[reportMissingImports]
        except Exception:
            return False

        sample_rate = 44100
        sample_count = int(sample_rate * (duration_ms / 1000.0))
        amplitude = int(32767 * 0.96)

        wave_data = array('h')
        for n in range(sample_count):
            sample = int(amplitude * math.sin(2 * math.pi * freq_hz * (n / sample_rate)))
            wave_data.append(sample)

        try:
            play_obj = sa.play_buffer(wave_data.tobytes(), 1, 2, sample_rate)
            play_obj.wait_done()
            return True
        except Exception:
            return False

    def start_global_alarm(
        self,
        alert_id: Optional[int] = None,
        reason: str = 'Manual global alarm start',
        requested_by: Optional[int] = None,
        severity: str = 'critical',
        source: str = 'desktop',
        play_local_alarm: bool = True,
    ) -> tuple[bool, str]:
        current = self.get_global_alarm_state()
        if current and current.get('alarm_active'):
            return False, 'Global alarm is already active'

        success = self.db.execute_query(
            """
            UPDATE alarm_control
            SET alarm_active = 1,
                alert_id = ?,
                severity = ?,
                source = ?,
                reason = ?,
                requested_by = ?,
                updated_at = CURRENT_TIMESTAMP,
                version = version + 1
            WHERE id = 1
            """,
            (alert_id, (severity or 'critical').lower(), source, reason, requested_by),
        )
        if not success:
            return False, 'Failed to activate global alarm'

        if play_local_alarm:
            self.start_alarm(duration_seconds=None)
        return True, 'Global alarm activated'

    def stop_global_alarm(
        self,
        reason: str = 'Manual global alarm stop',
        requested_by: Optional[int] = None,
        source: str = 'desktop',
        play_local_alarm: bool = True,
    ) -> tuple[bool, str]:
        success = self.db.execute_query(
            """
            UPDATE alarm_control
            SET alarm_active = 0,
                source = ?,
                reason = ?,
                requested_by = ?,
                updated_at = CURRENT_TIMESTAMP,
                version = version + 1
            WHERE id = 1
            """,
            (source, reason, requested_by),
        )
        if play_local_alarm:
            self.stop_alarm()
        if not success:
            return False, 'Failed to stop global alarm'
        return True, 'Global alarm stopped'

    def get_global_alarm_state(self) -> Optional[dict]:
        row = self.db.fetch_one(
            """
            SELECT alarm_active, alert_id, severity, source, reason, requested_by, updated_at, version
            FROM alarm_control
            WHERE id = 1
            """
        )
        if not row:
            return None

        return {
            'alarm_active': bool(row[0]),
            'alert_id': row[1],
            'severity': row[2],
            'source': row[3],
            'reason': row[4],
            'requested_by': row[5],
            'updated_at': row[6],
            'version': int(row[7] or 0),
        }

    def apply_global_alarm_state(self, state: dict, play_local_alarm: bool = True):
        if not state:
            return
        if not play_local_alarm:
            return
        if state.get('alarm_active'):
            self.start_alarm(duration_seconds=None)
        else:
            self.stop_alarm()

    def _log_alarm(self, alert_id: int, alarm_type: str, severity: str, details: str):
        # Validate alert exists before logging
        alert_exists = self.db.fetch_one("SELECT id FROM alerts WHERE id = ?", (alert_id,))
        if not alert_exists:
            # If alert doesn't exist, still log but with a null alert_id (or skip logging)
            # For now, just skip the optional alarm log if alert is gone
            return
        
        self.db.execute_query(
            """
            INSERT INTO alarm_logs (alert_id, alarm_type, severity, details, triggered_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (alert_id, alarm_type, severity, details, datetime.now().isoformat()),
        )
