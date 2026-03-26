"""Voice alert service with cross-platform TTS fallbacks."""

import platform
import subprocess
import threading
import time
from typing import Callable, Optional


class VoiceAlertService:
    """Handles text-to-speech conversion and emergency voice alerts."""

    DEFAULT_MESSAGE = 'Emergency! Evacuate now!'
    MAX_MESSAGE_LENGTH = 260

    def __init__(self):
        self._thread: Optional[threading.Thread] = None
        self._speaking = False
        self._lock = threading.Lock()
        self._process_lock = threading.Lock()
        self._active_process: Optional[subprocess.Popen] = None
        self._stop_requested = False
        self._last_error = ''
        self._tts_engine = self._init_tts_engine()

    def _init_tts_engine(self):
        """Initialize platform-appropriate TTS engine"""
        system = platform.system().lower()
        
        # Try pyttsx3 first (works on all platforms)
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty('rate', 150)
            engine.setProperty('volume', 1.0)
            return ('pyttsx3', engine)
        except Exception as e:
            self._last_error = f'pyttsx3 initialization failed: {e}'
            print(f"Warning: {self._last_error}")
        
        # Fall back to platform-specific TTS
        if system == 'windows':
            return ('windows_sapi', None)
        elif system == 'darwin':
            return ('macos', None)
        elif system == 'linux':
            return ('espeak', None)
        
        return (None, None)

    def speak_emergency_alert(
        self, 
        message: str = "Emergency! Evacuate now!", 
        callback: Optional[Callable] = None,
        is_async: bool = True
    ) -> bool:
        """
        Play emergency voice alert.

        Args:
            message: Voice alert message
            callback: Optional callback when speech completes
            is_async: Whether to run async (True) or block (False)

        Returns:
            True if speech started/completed, False if failed
        """
        with self._lock:
            if self._speaking:
                return False

            self._stop_requested = False
            self._speaking = True

        sanitized_message = (str(message or '').strip() or self.DEFAULT_MESSAGE)[: self.MAX_MESSAGE_LENGTH]

        if is_async:
            self._thread = threading.Thread(
                target=self._speak_sync,
                args=(sanitized_message, callback),
                daemon=True
            )
            self._thread.start()
            return True
        else:
            result = self._speak_sync(sanitized_message, callback)
            with self._lock:
                self._speaking = False
            return result

    def _speak_sync(self, message: str, callback: Optional[Callable]) -> bool:
        """Synchronously speak the message"""
        try:
            engine_type, engine = self._tts_engine
            
            if engine_type == 'pyttsx3':
                return self._speak_pyttsx3(engine, message)
            elif engine_type == 'windows_sapi':
                return self._speak_windows_sapi(message)
            elif engine_type == 'macos':
                return self._speak_macos(message)
            elif engine_type == 'espeak':
                return self._speak_espeak(message)
            else:
                self._last_error = 'No TTS engine available'
                print(f"Warning: {self._last_error}")
                return False
        except Exception as exc:
            self._last_error = f'Voice alert error: {exc}'
            print(f"Warning: {self._last_error}")
            return False
        finally:
            with self._lock:
                self._speaking = False
            if callback:
                try:
                    callback()
                except Exception:
                    pass

    @staticmethod
    def _speak_pyttsx3(engine, message: str) -> bool:
        """Use pyttsx3 for cross-platform TTS"""
        try:
            engine.say(message)
            engine.runAndWait()
            return True
        except Exception as exc:
            print(f"pyttsx3 error: {exc}")
            return False

    def _run_stoppable_process(self, command: list[str], timeout_seconds: float) -> bool:
        """Run speech subprocess and allow cooperative cancellation."""
        try:
            process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as exc:
            self._last_error = f'Failed to start speech process: {exc}'
            return False

        with self._process_lock:
            self._active_process = process

        deadline = time.time() + max(4.0, timeout_seconds)
        try:
            while process.poll() is None:
                if self._stop_requested:
                    process.terminate()
                    return False
                if time.time() > deadline:
                    process.terminate()
                    self._last_error = 'Speech process timed out'
                    return False
                time.sleep(0.08)
            return True
        finally:
            with self._process_lock:
                if self._active_process is process:
                    self._active_process = None

    def _speak_windows_sapi(self, message: str) -> bool:
        """Use native Windows SpeechSynthesizer via PowerShell (no pyttsx3 dependency)."""
        safe_message = message.replace("'", "''")
        script = (
            "Add-Type -AssemblyName System.Speech; "
            "$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "$voice.Rate = 1; "
            "$voice.Volume = 100; "
            f"$voice.Speak('{safe_message}');"
        )
        timeout = min(35.0, 8.0 + (len(message) * 0.1))
        return self._run_stoppable_process(['powershell', '-NoProfile', '-Command', script], timeout)

    def _speak_macos(self, message: str) -> bool:
        """Use macOS say command"""
        timeout = min(35.0, 7.0 + (len(message) * 0.1))
        return self._run_stoppable_process(['say', '-r', '150', message], timeout)

    def _speak_espeak(self, message: str) -> bool:
        """Use espeak on Linux"""
        timeout = min(35.0, 7.0 + (len(message) * 0.1))
        return self._run_stoppable_process(['espeak', '-s', '150', message], timeout)

    def stop_speaking(self) -> bool:
        """Stop current speech if any"""
        with self._lock:
            self._stop_requested = True
            self._speaking = False
        
        engine_type, engine = self._tts_engine
        if engine_type == 'pyttsx3' and engine:
            try:
                engine.stop()
                return True
            except Exception:
                pass

        with self._process_lock:
            if self._active_process and self._active_process.poll() is None:
                try:
                    self._active_process.terminate()
                    return True
                except Exception:
                    pass
        
        return False

    def is_speaking(self) -> bool:
        """Check if currently speaking"""
        with self._lock:
            return self._speaking

    def get_engine_name(self) -> str:
        """Get active speech engine name for diagnostics."""
        return str(self._tts_engine[0] or 'none')

    def get_last_error(self) -> str:
        """Get last TTS error for diagnostics."""
        return self._last_error

    def get_predefined_messages(self) -> dict[str, str]:
        """Get predefined emergency alert messages"""
        return {
            'evacuation': 'Emergency! Evacuate now! Leave the area immediately!',
            'critical': 'Critical emergency detected! Take emergency precautions!',
            'lockdown': 'Lockdown in effect! Stay indoors and lock doors!',
            'fire': 'Fire emergency! Evacuate to the nearest safe exit!',
            'medical': 'Medical emergency reported! Emergency services dispatched!',
            'shelter': 'Seek shelter immediately! Warning alert in effect!',
            'all_clear': 'All clear signal. The emergency has ended.',
        }

    def speak_predefined(
        self, 
        message_key: str,
        is_async: bool = True,
        callback: Optional[Callable] = None
    ) -> bool:
        """Speak a predefined message"""
        messages = self.get_predefined_messages()
        if message_key not in messages:
            return False
        
        return self.speak_emergency_alert(
            message=messages[message_key],
            is_async=is_async,
            callback=callback
        )
