"""
Community Emergency Alert System
Main Application (Desktop GUI with Tkinter)
"""

import os
import sys
import time
import ipaddress
import atexit
import tkinter as tk
from tkinter import ttk, messagebox
import threading
import importlib
import random
from pathlib import Path
from urllib.parse import urlparse

try:
    import msvcrt  # Windows file lock support
except Exception:
    msvcrt = None

try:
    import fcntl  # Unix file lock support
except Exception:
    fcntl = None


# Keep execution anchored to the project folder for reliable relative imports and files.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if Path.cwd() != PROJECT_ROOT:
    os.chdir(PROJECT_ROOT)


# Resolve the expected interpreter inside local virtual environment.
def _project_venv_python() -> Path:
    if os.name == 'nt':
        return PROJECT_ROOT / '.venv' / 'Scripts' / 'python.exe'
    return PROJECT_ROOT / '.venv' / 'bin' / 'python'


# Re-exec with project venv so launches from random IDE terminals are consistent.
def _maybe_reexec_in_project_venv() -> None:
    """Re-run the app with project venv Python so startup works from plain terminal launches."""
    if os.getenv('NIXSAFETY_VENV_REEXEC') == '1':
        return

    venv_python = _project_venv_python()
    if not venv_python.exists():
        return

    try:
        current_python = Path(sys.executable).resolve()
        target_python = venv_python.resolve()
    except Exception:
        return

    if current_python == target_python:
        return

    try:
        os.environ['NIXSAFETY_VENV_REEXEC'] = '1'
        os.execv(str(target_python), [str(target_python), *sys.argv])
    except OSError as exc:
        print(f"[WARNING] Could not switch to project virtual environment automatically: {exc}")


_maybe_reexec_in_project_venv()


_APP_LOCK_HANDLE = None
_APP_LOCK_PATH = PROJECT_ROOT / '.nixsafety_app.lock'


def _acquire_single_instance_lock() -> tuple[bool, str]:
    """Acquire process lock so only one desktop instance runs at a time."""
    global _APP_LOCK_HANDLE

    try:
        lock_file = open(_APP_LOCK_PATH, 'a+', encoding='utf-8')
        lock_file.seek(0)
        lock_file.truncate(0)
        lock_file.write(str(os.getpid()))
        lock_file.flush()

        if os.name == 'nt' and msvcrt:
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
        elif fcntl:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        else:
            # If platform locking is unavailable, continue without hard lock.
            pass

        _APP_LOCK_HANDLE = lock_file
        return True, 'ok'
    except Exception:
        return False, 'Another NixSafety desktop instance is already running.'


def _release_single_instance_lock() -> None:
    global _APP_LOCK_HANDLE
    if not _APP_LOCK_HANDLE:
        return

    try:
        if os.name == 'nt' and msvcrt:
            _APP_LOCK_HANDLE.seek(0)
            msvcrt.locking(_APP_LOCK_HANDLE.fileno(), msvcrt.LK_UNLCK, 1)
        elif fcntl:
            fcntl.flock(_APP_LOCK_HANDLE.fileno(), fcntl.LOCK_UN)
    except Exception:
        pass

    try:
        _APP_LOCK_HANDLE.close()
    except Exception:
        pass

    _APP_LOCK_HANDLE = None


atexit.register(_release_single_instance_lock)

from database import DatabaseManager
from services import (
    UserService,
    AlertService,
    NotificationService,
    AlarmEngine,
    RealtimeMonitorService,
    GovernmentReportService,
    VoiceAlertService,
)
try:
    # Optional integration: keep app startup alive even if this module cannot load.
    from services.external_device_service import ExternalDeviceService
except Exception:
    ExternalDeviceService = None
from ui import (
    IncidentReportingUI,
    AlertsViewerUI,
    DashboardUI,
    NotificationsUI
)

try:
    # Optional drag-and-drop support (desktop still runs without this package).
    TkinterDnD = importlib.import_module('tkinterdnd2').TkinterDnD
    HAS_TK_DND = True
except Exception:
    TkinterDnD = None
    HAS_TK_DND = False


def _preload_required_modules() -> tuple[bool, str]:
    """Import essential modules early so startup failures are explicit."""
    # Hard requirements for core app functionality.
    required = [
        'database',
        'services.user_service',
        'services.alert_service',
        'services.notification_service',
        'services.alarm_engine',
        'services.realtime_monitor',
        'services.government_report_service',
        'ui.reporting_ui',
        'ui.alerts_viewer_ui',
        'ui.dashboard_ui',
        'ui.notifications_ui',
    ]
    for module_name in required:
        try:
            importlib.import_module(module_name)
        except Exception as exc:
            return False, f"Failed to import {module_name}: {exc}"

    # Optional modules are checked separately so startup stays resilient.
    optional = [
        'services.external_device_service',
        'ui.auth_ui',
    ]
    for module_name in optional:
        try:
            importlib.import_module(module_name)
        except Exception as exc:
            print(f"[WARNING] Optional module unavailable: {module_name} -> {exc}")

    return True, 'ok'


def _write_startup_error_log(error_text: str):
    # Persist startup failures so double-click launches still leave diagnostics.
    try:
        log_path = PROJECT_ROOT / 'startup_error.log'
        with open(log_path, 'a', encoding='utf-8') as handle:
            handle.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}]\n{error_text}\n")
    except Exception:
        pass


class EmergencyAlertApp:
    """Main application window for Emergency Alert System"""
    # Core app shell that wires services, role UI, alarms, and lifecycle hooks.

    ROLE_THEME = {
        'citizen': {
            'header_bg': '#0f4c5c',
            'header_fg': '#f6fff8',
            'status_bg': '#1d7874',
            'status_fg': '#f6fff8'
        },
        'community_security': {
            'header_bg': '#7f1d1d',
            'header_fg': '#fff7ed',
            'status_bg': '#991b1b',
            'status_fg': '#fff7ed'
        },
        'government_security': {
            'header_bg': '#1e3a8a',
            'header_fg': '#eff6ff',
            'status_bg': '#1d4ed8',
            'status_fg': '#eff6ff'
        }
    }

    APP_THEME = {
        'light': {
            'root_bg': '#edf2f7',
            'main_bg': '#f5f7fb',
            'surface_bg': '#ffffff',
            'surface_alt': '#eef3f8',
            'border': '#cbd5e1',
            'text': '#0f172a',
            'text_muted': '#475569',
            'button_bg': '#ffffff',
            'button_fg': '#0f172a'
        },
        'dark': {
            'root_bg': '#0f172a',
            'main_bg': '#111827',
            'surface_bg': '#1f2937',
            'surface_alt': '#263244',
            'border': '#374151',
            'text': '#e5e7eb',
            'text_muted': '#cbd5e1',
            'button_bg': '#1f2937',
            'button_fg': '#e5e7eb'
        }
    }
    
    def __init__(self, root):
        """
        Initialize application
        
        Args:
            root: Tkinter root window
        """
        self.root = root
        self.root.title("🚨 Community Emergency Alert System")
        
        # Detect screen size and set optimal window geometry
        self.root.update_idletasks()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # Adaptive window sizing based on screen resolution
        if screen_width >= 3840:  # 4K display / projector
            window_w, window_h = 2560, 1440
            min_w, min_h = 1920, 1080
        elif screen_width >= 2560:  # High-res or multiple monitors
            window_w, window_h = 1920, 1080
            min_w, min_h = 1200, 900
        elif screen_width >= 1920:  # Full HD
            window_w, window_h = 1400, 900
            min_w, min_h = 1000, 700
        else:  # Laptop or small screen
            window_w, window_h = 1100, 700
            min_w, min_h = 900, 600

        # Clamp target size for small displays/IDE hosted windows.
        max_w = max(800, screen_width - 60)
        max_h = max(520, screen_height - 90)
        window_w = min(window_w, max_w)
        window_h = min(window_h, max_h)

        # Keep minimums realistic for small screens while preserving desktop usability.
        min_w = min(min_w, max(760, int(screen_width * 0.85)))
        min_h = min(min_h, max(500, int(screen_height * 0.80)))
        self.root.minsize(min_w, min_h)
        
        # Center window on screen
        x = (screen_width - window_w) // 2
        y = (screen_height - window_h) // 2
        self.root.geometry(f"{window_w}x{window_h}+{x}+{y}")
        
        # Load app icon if available
        self._load_app_icon()
        
        self.theme_mode = 'light'
        self.root.configure(bg=self.APP_THEME[self.theme_mode]['root_bg'])
        
        # Database and Services
        self.db = DatabaseManager()
        self.user_service = UserService(self.db)
        self.alert_service = AlertService(self.db)
        self.notification_service = NotificationService(self.db)
        self.external_device_service = ExternalDeviceService(self.db) if ExternalDeviceService else None
        self.alarm_engine = AlarmEngine(self.db)
        self.realtime_monitor = RealtimeMonitorService(self.db, poll_seconds=5)
        self.government_report_service = GovernmentReportService()
        self.voice_alert_service = VoiceAlertService()

        # Remove known demo alerts on startup so all dashboards remain production-clean.
        self._purge_demo_alerts_on_startup()
        
        # Current user
        self.current_user = None
        self._services_started = False
        
        # UI components
        self.main_frame = None
        self.notebook = None
        self.notification_thread = None
        self.running = True
        self._has_seen_alarm_control_state = False
        self._nav_buttons_widgets = []
        self._nav_menu_button = None
        self._nav_menu_items = []
        self._settings_buttons_widgets = []
        self._settings_menu_button = None
        self._settings_menu_items = []
        self._nav_compact_mode = None
        self._settings_compact_mode = None
        self._ui_density = 'regular'
        self._broadcast_status_label = None
        self._lazy_tabs: list[dict] = []
        
        # Setup UI
        self._setup_styles(self.theme_mode)
        self._setup_ui()
        self.root.bind('<Configure>', self._on_root_resize)

    def _purge_demo_alerts_on_startup(self):
        """Purge demo-seeded alert rows unless explicitly disabled."""
        if os.getenv('NIXSAFETY_KEEP_DEMO_DATA', '').strip().lower() in {'1', 'true', 'yes'}:
            return

        try:
            removed = self.alert_service.purge_demo_alerts()
            if removed:
                print(f"[INFO] Removed {removed} demo alert(s) from operational views.")
        except Exception as exc:
            print(f"[WARNING] Demo alert purge failed during startup: {exc}")
    
    def _load_app_icon(self):
        """Load app icon from file with graceful fallback."""
        icon_paths = [
            Path(__file__).parent / 'app_icon.png',
            Path(__file__).parent / 'app_icon.ico',
            Path(__file__).parent / 'static' / 'icon.png',
        ]
        
        for icon_path in icon_paths:
            if icon_path.exists():
                try:
                    if icon_path.suffix.lower() == '.ico':
                        self.root.iconbitmap(str(icon_path))
                    else:
                        try:
                            from PIL import Image, ImageTk
                            img = Image.open(str(icon_path))
                            img.thumbnail((256, 256), Image.Resampling.LANCZOS)
                            photo = ImageTk.PhotoImage(img)
                            self.root.iconphoto(False, photo)
                        except ImportError:
                            # PIL not available, try default
                            if os.name == 'nt':
                                self.root.iconbitmap(default='')
                    return
                except Exception as e:
                    print(f"[WARNING] Failed to load icon from {icon_path}: {e}")
        
        # Fallback: use system default if available
        try:
            if os.name == 'nt':  # Windows
                self.root.iconbitmap(default='')
        except Exception:
            pass

    def _setup_styles(self, mode: str = 'light'):
        """Create a cleaner modern ttk look across the app."""
        style = ttk.Style()
        style.theme_use('clam')

        palette = self.APP_THEME.get(mode, self.APP_THEME['light'])

        style.configure('Main.TFrame', background=palette['main_bg'])
        style.configure('Main.TNotebook', background=palette['main_bg'], borderwidth=0)
        style.configure('Main.TNotebook.Tab', padding=(16, 9), font=('Segoe UI', 11, 'bold'))
        style.map(
            'Main.TNotebook.Tab',
            background=[('selected', palette['button_bg'])],
            foreground=[('selected', palette['button_fg'])]
        )
        style.configure('Card.TLabelframe', background=palette['surface_bg'], borderwidth=1, relief='solid')
        style.configure('Card.TLabelframe.Label', font=('Segoe UI', 10, 'bold'))
        style.configure(
            'Primary.TButton',
            font=('Segoe UI', 10, 'bold'),
            background='#0f766e' if mode == 'light' else '#0f766e',
            foreground='#ffffff',
            borderwidth=0,
            padding=(12, 7)
        )
        style.map('Primary.TButton', background=[('active', '#115e59')])
        style.configure(
            'Secondary.TButton',
            font=('Segoe UI', 10),
            background=palette['surface_bg'],
            foreground=palette['text'],
            bordercolor=palette['border'],
            relief='solid',
            padding=(11, 7)
        )
        style.configure('SectionTitle.TLabel', font=('Segoe UI', 16, 'bold'), background=palette['main_bg'])
        style.configure('Subtle.TLabel', font=('Segoe UI', 10), background=palette['main_bg'], foreground=palette['text_muted'])
        style.configure('CardTitle.TLabel', font=('Segoe UI', 11, 'bold'), background=palette['surface_bg'], foreground=palette['text'])
        style.configure('TLabel', font=('Segoe UI', 11), background=palette['main_bg'], foreground=palette['text'])
        style.configure('Treeview', rowheight=30, font=('Segoe UI', 10), background=palette['surface_bg'], fieldbackground=palette['surface_bg'])
        style.configure('Treeview.Heading', font=('Segoe UI', 10, 'bold'))
        style.map('Treeview', background=[('selected', '#dbeafe' if mode == 'light' else '#334155')], foreground=[('selected', palette['text'])])
        style.configure('TEntry', padding=6)
        style.configure('TCombobox', padding=4)
        style.configure('TLabelframe', background=palette['surface_bg'])
        style.configure('TLabelframe.Label', font=('Segoe UI', 10, 'bold'))
        self.root.configure(bg=palette['root_bg'])
        self._apply_density_styles(self.root.winfo_width())

    def _apply_density_styles(self, width: int):
        """Scale text, button size, and spacing for compact/regular/relaxed layouts."""
        if width <= 0:
            return

        if width < 1080:
            density = 'compact'
        elif width > 1500:
            density = 'relaxed'
        else:
            density = 'regular'

        if density == self._ui_density:
            return

        self._ui_density = density
        style = ttk.Style()

        if density == 'compact':
            tab_font = ('Segoe UI', 10, 'bold')
            tab_padding = (10, 6)
            title_font = ('Segoe UI', 14, 'bold')
            subtle_font = ('Segoe UI', 9)
            label_font = ('Segoe UI', 10)
            card_font = ('Segoe UI', 10, 'bold')
            btn_font = ('Segoe UI', 9, 'bold')
            secondary_font = ('Segoe UI', 9)
            tree_row_height = 26
            btn_padding = (10, 6)
            secondary_padding = (8, 5)
        elif density == 'relaxed':
            tab_font = ('Segoe UI', 11, 'bold')
            tab_padding = (18, 10)
            title_font = ('Segoe UI', 17, 'bold')
            subtle_font = ('Segoe UI', 10)
            label_font = ('Segoe UI', 11)
            card_font = ('Segoe UI', 12, 'bold')
            btn_font = ('Segoe UI', 11, 'bold')
            secondary_font = ('Segoe UI', 10)
            tree_row_height = 32
            btn_padding = (14, 8)
            secondary_padding = (12, 7)
        else:
            tab_font = ('Segoe UI', 11, 'bold')
            tab_padding = (14, 8)
            title_font = ('Segoe UI', 16, 'bold')
            subtle_font = ('Segoe UI', 10)
            label_font = ('Segoe UI', 11)
            card_font = ('Segoe UI', 11, 'bold')
            btn_font = ('Segoe UI', 10, 'bold')
            secondary_font = ('Segoe UI', 10)
            tree_row_height = 30
            btn_padding = (12, 7)
            secondary_padding = (10, 6)

        style.configure('Main.TNotebook.Tab', padding=tab_padding, font=tab_font)
        style.configure('SectionTitle.TLabel', font=title_font)
        style.configure('Subtle.TLabel', font=subtle_font)
        style.configure('TLabel', font=label_font)
        style.configure('CardTitle.TLabel', font=card_font)
        style.configure('Primary.TButton', font=btn_font, padding=btn_padding)
        style.configure('Secondary.TButton', font=secondary_font, padding=secondary_padding)
        style.configure('Treeview', rowheight=tree_row_height, font=('Segoe UI', max(8, label_font[1] - 1)))
        style.configure('Treeview.Heading', font=('Segoe UI', label_font[1], 'bold'))
    
    def _setup_ui(self):
        """Setup app with direct quick-access personas (no login/register screen)."""
        self._ensure_quick_access_users()
        default_user = self._get_default_start_user()
        if not default_user:
            messagebox.showerror('Startup Error', 'Unable to initialize quick-access users.')
            return
        self._activate_user(default_user)

    # Switch the active role context and rebuild the main workspace.
    def _activate_user(self, user):
        """Activate a user profile and render main UI."""
        self.current_user = user
        self.theme_mode = user.theme_preference if user.theme_preference in {'light', 'dark'} else 'light'
        self._setup_styles(self.theme_mode)
        print(f"\n[OK] Profile active: '{user.name}' ({user.role})")

        self._create_main_ui()

        if not self._services_started:
            self.root.after(250, self._start_background_services_once)

    def _start_background_services_once(self):
        """Start background services after first UI paint to improve perceived startup speed."""
        if self._services_started:
            return

        self._start_notification_thread()
        self.realtime_monitor.start(
            self._on_verified_alert_detected,
            self._on_alarm_control_change_detected,
        )
        self._services_started = True

    def _ensure_quick_access_users(self):
        """Create default personas so the app starts without login/registration."""
        defaults = [
            {
                'name': 'Citizen Demo',
                'email': 'citizen@nixsafety.local',
                'phone': '08000000001',
                'location': 'Central District',
                'password': 'demo1234',
                'role': 'citizen',
            },
            {
                'name': 'Community Security Lead',
                'email': 'community.guard@nixsafety.local',
                'phone': '08000000002',
                'location': 'Central District',
                'password': 'demo1234',
                'role': 'community_security',
            },
            {
                'name': 'Government Security Command',
                'email': 'gov.command@nixsafety.local',
                'phone': '08000000003',
                'location': 'National Command Center',
                'password': 'demo1234',
                'role': 'government_security',
            },
        ]

        existing_rows = self.db.fetch_all("SELECT LOWER(email) FROM users") or []
        existing_emails = {str(row[0] or '').strip().lower() for row in existing_rows}

        for item in defaults:
            email = str(item['email']).strip().lower()
            if email in existing_emails:
                continue
            self.user_service.register_user(
                item['name'],
                item['email'],
                item['phone'],
                item['location'],
                item['password'],
                item['role'],
            )
            existing_emails.add(email)

    def _get_default_start_user(self):
        """Prefer community security profile for command-first startup demo."""
        community = self.user_service.get_users_by_role('community_security')
        if community:
            return community[0]
        users = self.user_service.get_all_users()
        return users[0] if users else None
    
    # Build the full role-based desktop layout after authentication.
    def _create_main_ui(self):
        """Create main application UI after authentication"""
        
        # Create main frame if not exists
        if self.main_frame:
            self.main_frame.destroy()
        
        self.main_frame = ttk.Frame(self.root, style='Main.TFrame')
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        self._settings_buttons_widgets = []
        self._settings_menu_items = []
        self._settings_menu_button = None
        
        theme = self.ROLE_THEME.get(self.current_user.role, self.ROLE_THEME['citizen'])
        app_palette = self.APP_THEME.get(self.theme_mode, self.APP_THEME['light'])

        # Top navigation with 3-zone layout: identity, nav, controls.
        top_nav = tk.Frame(self.main_frame, bg=theme['header_bg'], bd=0, highlightthickness=0, height=74)
        top_nav.pack(fill=tk.X, side=tk.TOP)
        top_nav.pack_propagate(False)

        nav_shell = tk.Frame(top_nav, bg=theme['header_bg'])
        nav_shell.pack(fill=tk.BOTH, expand=True, padx=12, pady=8)
        nav_shell.grid_columnconfigure(0, weight=0)
        nav_shell.grid_columnconfigure(1, weight=1)
        nav_shell.grid_columnconfigure(2, weight=0)

        # Left: product identity + active profile context.
        left_nav = tk.Frame(nav_shell, bg=theme['header_bg'])
        left_nav.grid(row=0, column=0, sticky='w')

        tk.Label(
            left_nav,
            text="🚨 NixSafety",
            font=("Segoe UI", 14, "bold"),
            bg=theme['header_bg'],
            fg=theme['header_fg']
        ).pack(anchor='w')

        user_summary = f"👤 {self.current_user.name}  •  {self.current_user.role.replace('_', ' ').title()}  •  📍 {self.current_user.location}"
        tk.Label(
            left_nav,
            text=user_summary,
            font=("Segoe UI", 8),
            bg=theme['header_bg'],
            fg=theme['header_fg']
        ).pack(anchor='w', pady=(2, 0))

        # Center: navigation buttons.
        center_nav = tk.Frame(nav_shell, bg=theme['header_bg'])
        center_nav.grid(row=0, column=1, sticky='ew', padx=14)
        
        nav_buttons = []
        if self.current_user.role == 'citizen':
            nav_buttons = [
                ("📊 Dashboard", lambda: self._switch_tab(0)),
                ("🚨 Report Incident", lambda: self._switch_tab(1)),
                ("📋 View Alerts", lambda: self._switch_tab(2)),
                ("🔔 Notifications", lambda: self._switch_tab(3))
            ]
        elif self.current_user.role == 'community_security':
            nav_buttons = [
                ("📊 Dashboard", lambda: self._switch_tab(0)),
                ("🛡️ Verify & Alarm", lambda: self._switch_tab(1)),
                ("👥 Reporter Console", lambda: self._switch_tab(2)),
                ("🔔 Notifications", lambda: self._switch_tab(3))
            ]
        else:  # government_security
            nav_buttons = [
                ("📊 Dashboard", lambda: self._switch_tab(0)),
                ("🏛️ Gov Queue", lambda: self._switch_tab(1)),
                ("👥 Reporter Console", lambda: self._switch_tab(2)),
                ("🔔 Notifications", lambda: self._switch_tab(3))
            ]
        
        for btn_text, cmd in nav_buttons:
            nav_btn = tk.Button(
                center_nav,
                text=btn_text,
                command=cmd,
                bg=theme['header_bg'],
                fg=theme['header_fg'],
                activebackground=theme['status_bg'],
                activeforeground=theme['header_fg'],
                relief=tk.FLAT,
                font=("Segoe UI", 9, "bold"),
                padx=11,
                pady=6,
                cursor='hand2',
                bd=0
            )
            nav_btn.pack(side=tk.LEFT, padx=4)
            self._nav_buttons_widgets.append(nav_btn)

        self._nav_menu_items = nav_buttons
        self._nav_menu_button = tk.Button(
            center_nav,
            text='☰ Menu',
            command=self._show_compact_nav_menu,
            bg=theme['header_bg'],
            fg=theme['header_fg'],
            activebackground=theme['status_bg'],
            activeforeground=theme['header_fg'],
            relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"),
            padx=11,
            pady=6,
            cursor='hand2',
            bd=0
        )

        # Right: action controls.
        right_nav = tk.Frame(nav_shell, bg=theme['header_bg'])
        right_nav.grid(row=0, column=2, sticky='e')
        
        # Alarm controls (security always; citizens only during high-emergency conditions)
        if self.current_user.role in {'citizen', 'community_security', 'government_security'}:
            alarm_ctrl = tk.Frame(right_nav, bg=theme['header_bg'])
            alarm_ctrl.pack(side=tk.LEFT, padx=(0, 8))
            
            start_alarm = tk.Button(
                alarm_ctrl,
                text="🔴 Start Alarm",
                command=self._start_global_alarm,
                bg='#dc2626',
                fg='#ffffff',
                activebackground='#991b1b',
                relief=tk.FLAT,
                font=("Segoe UI", 8, "bold"),
                padx=8,
                pady=4,
                cursor='hand2'
            )
            start_alarm.pack(side=tk.LEFT, padx=2)
            
            stop_alarm = tk.Button(
                alarm_ctrl,
                text="⏹️ Stop Alarm",
                command=self._stop_global_alarm,
                bg='#059669',
                fg='#ffffff',
                activebackground='#047857',
                relief=tk.FLAT,
                font=("Segoe UI", 8, "bold"),
                padx=8,
                pady=4,
                cursor='hand2'
            )
            stop_alarm.pack(side=tk.LEFT, padx=2)

            show_qr = tk.Button(
                alarm_ctrl,
                text="▣ QR",
                command=self._show_phone_broadcast_qr,
                bg='#1e3a8a',
                fg='#ffffff',
                activebackground='#1e40af',
                relief=tk.FLAT,
                font=("Segoe UI", 8, "bold"),
                padx=7,
                pady=4,
                cursor='hand2'
            )
            show_qr.pack(side=tk.LEFT, padx=(2, 2))

            self._broadcast_status_label = tk.Label(
                alarm_ctrl,
                text='Broadcast: Idle',
                bg='#334155',
                fg='#e2e8f0',
                font=("Segoe UI", 8, "bold"),
                padx=8,
                pady=4,
            )
            self._broadcast_status_label.pack(side=tk.LEFT, padx=(8, 2))

            tk.Frame(right_nav, bg='#94a3b8', width=1, height=30).pack(side=tk.LEFT, padx=8)
        
        # Demo and settings
        settings = tk.Frame(right_nav, bg=theme['header_bg'])
        settings.pack(side=tk.LEFT)

        def _register_setting_button(text: str, command, padx: int = 2):
            btn = tk.Button(
                settings,
                text=text,
                command=command,
                bg=app_palette['button_bg'],
                fg=app_palette['button_fg'],
                relief=tk.FLAT,
                font=("Segoe UI", 8),
                padx=7,
                pady=4,
                cursor='hand2'
            )
            btn.pack(side=tk.LEFT, padx=padx)
            self._settings_buttons_widgets.append(btn)
            self._settings_menu_items.append((text, command))
            return btn
        
        _register_setting_button("▶️ Demo", self._simulate_emergency)
        _register_setting_button(f"🌓 {self.theme_mode[0].upper()}", self._toggle_theme)
        _register_setting_button("🔁 Switch User", self._switch_profile_dialog)

        if self.current_user.role in {'community_security', 'government_security'}:
            _register_setting_button("🚨 Siren", self._open_alarm_profile_dialog)

        self._settings_menu_button = tk.Button(
            settings,
            text='⚙ Menu',
            command=self._show_compact_settings_menu,
            bg=app_palette['button_bg'],
            fg=app_palette['button_fg'],
            activebackground=theme['status_bg'],
            activeforeground=theme['header_fg'],
            relief=tk.FLAT,
            font=("Segoe UI", 9, "bold"),
            padx=9,
            pady=4,
            cursor='hand2',
            bd=0
        )

        self._update_nav_responsive()
        
        # Store notebook for tab switching
        notebook_padding = {'compact': (8, 8), 'regular': (10, 10), 'relaxed': (14, 14)}.get(self._ui_density, (10, 10))
        self.notebook = ttk.Notebook(self.main_frame, style='Main.TNotebook')
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=notebook_padding[0], pady=notebook_padding[1])

        self._lazy_tabs = []

        self._add_lazy_tab(
            "📊 Dashboard",
            lambda parent: DashboardUI(
                self.alert_service,
                self.user_service,
                self.notification_service,
                self.alarm_engine,
                self.voice_alert_service,
            ).create_dashboard_ui(parent, self.current_user)
        )

        if self.current_user.role == 'citizen':
            self._add_lazy_tab(
                "🚨 Report Incident",
                lambda parent: IncidentReportingUI(
                    self.alert_service,
                    self.notification_service,
                ).create_report_ui(parent, self.current_user)
            )

        tab_title = "📋 View Alerts"
        if self.current_user.role == 'community_security':
            tab_title = "🛡️ Verify & Trigger Alarm"
        elif self.current_user.role == 'government_security':
            tab_title = "🏛️ Government Queue"

        self._add_lazy_tab(
            tab_title,
            lambda parent: AlertsViewerUI(
                self.alert_service,
                self.user_service,
                self.notification_service,
                self.external_device_service,
                self.alarm_engine,
                self.government_report_service,
                self._on_alert_verified_in_ui,
            ).create_viewer_ui(parent, self.current_user)
        )

        if self.current_user.role in {'community_security', 'government_security'}:
            self._add_lazy_tab(
                "👥 Reporter Console",
                lambda parent: AlertsViewerUI(
                    self.alert_service,
                    self.user_service,
                    self.notification_service,
                    self.external_device_service,
                    self.alarm_engine,
                    self.government_report_service,
                    self._on_alert_verified_in_ui,
                ).create_reporter_console_ui(parent, self.current_user)
            )

        self._add_lazy_tab(
            "🔔 Notifications",
            lambda parent: NotificationsUI(
                self.notification_service,
                self.alert_service,
                self.user_service,
            ).create_notifications_ui(parent, self.current_user)
        )

        self._add_lazy_tab(
            "🚦 Command Center",
            lambda parent: self._create_command_center_tab(parent)
        )

        self.notebook.bind('<<NotebookTabChanged>>', self._on_notebook_tab_changed)
        self.root.after(120, lambda: self._load_notebook_tab(0))
        
        # Status bar
        status_padding = {'compact': (12, 8), 'regular': (20, 10), 'relaxed': (26, 12)}.get(self._ui_density, (20, 10))
        status_frame = tk.Frame(self.main_frame, bg=theme['status_bg'])
        status_frame.pack(fill=tk.X, padx=status_padding[0], pady=status_padding[1])
        
        status_label = tk.Label(
            status_frame,
            text=(
                f"Pipeline: Citizen -> Community Security -> Alarm -> Govt Report | "
                f"Live Alerts: {self.alert_service.get_alert_count()} | Users: {self.user_service.get_user_count()}"
            ),
            font=("Segoe UI", 9, "bold"),
            bg=theme['status_bg'],
            fg=theme['status_fg'],
            padx=10,
            pady=6
        )
        status_label.pack(side=tk.LEFT)
    
    def _refresh_ui(self):
        """Refresh the main UI"""
        if self.current_user:
            self._create_main_ui()
            messagebox.showinfo("Success", "Interface refreshed")

    def _switch_tab(self, tab_index: int):
        """Switch to a specific tab"""
        if self.notebook:
            self.notebook.select(tab_index)

    def _add_lazy_tab(self, title: str, loader):
        """Register a tab with deferred widget construction."""
        placeholder = ttk.Frame(self.notebook, style='Main.TFrame')
        self.notebook.add(placeholder, text=title)
        self._lazy_tabs.append({'title': title, 'loader': loader, 'container': placeholder, 'loaded': False})

    def _load_notebook_tab(self, tab_index: int):
        if tab_index < 0 or tab_index >= len(self._lazy_tabs):
            return

        entry = self._lazy_tabs[tab_index]
        if entry.get('loaded'):
            return

        try:
            built = entry['loader'](entry['container'])
            if built is not None and built.winfo_manager() == '':
                built.pack(fill=tk.BOTH, expand=True)
            entry['loaded'] = True
        except Exception as exc:
            msg = f"Failed loading tab '{entry.get('title', 'Unknown')}': {exc}"
            tk.Label(entry['container'], text=msg, fg='#991b1b', bg='#fef2f2', justify=tk.LEFT).pack(fill=tk.X, padx=12, pady=12)
            entry['loaded'] = True

    def _on_notebook_tab_changed(self, _event=None):
        if not self.notebook:
            return
        try:
            idx = int(self.notebook.index(self.notebook.select()))
        except Exception:
            return
        self._load_notebook_tab(idx)

    def _on_root_resize(self, _event=None):
        self._update_nav_responsive()
        self._apply_density_styles(self.root.winfo_width())

    def _show_compact_nav_menu(self):
        if not self._nav_menu_button or not self._nav_menu_items:
            return

        menu = tk.Menu(self.root, tearoff=0)
        for label, cmd in self._nav_menu_items:
            menu.add_command(label=label, command=cmd)

        x = self._nav_menu_button.winfo_rootx()
        y = self._nav_menu_button.winfo_rooty() + self._nav_menu_button.winfo_height()
        menu.tk_popup(x, y)

    def _show_compact_settings_menu(self):
        if not self._settings_menu_button or not self._settings_menu_items:
            return

        menu = tk.Menu(self.root, tearoff=0)
        for label, cmd in self._settings_menu_items:
            menu.add_command(label=label, command=cmd)

        x = self._settings_menu_button.winfo_rootx()
        y = self._settings_menu_button.winfo_rooty() + self._settings_menu_button.winfo_height()
        menu.tk_popup(x, y)

    def _update_nav_responsive(self):
        """Collapse nav/settings controls into compact menus on narrow widths."""
        if not self._nav_buttons_widgets or not self._nav_menu_button:
            return

        width = self.root.winfo_width()

        nav_compact = width < 1060
        if nav_compact != self._nav_compact_mode:
            self._nav_compact_mode = nav_compact
            if nav_compact:
                for btn in self._nav_buttons_widgets:
                    btn.pack_forget()
                self._nav_menu_button.pack(side=tk.LEFT, padx=4)
            else:
                self._nav_menu_button.pack_forget()
                for btn in self._nav_buttons_widgets:
                    btn.pack(side=tk.LEFT, padx=4)

        if self._settings_buttons_widgets and self._settings_menu_button:
            settings_compact = width < 1320
            if settings_compact != self._settings_compact_mode:
                self._settings_compact_mode = settings_compact
                if settings_compact:
                    for btn in self._settings_buttons_widgets:
                        btn.pack_forget()
                    self._settings_menu_button.pack(side=tk.LEFT, padx=2)
                else:
                    self._settings_menu_button.pack_forget()
                    for btn in self._settings_buttons_widgets:
                        btn.pack(side=tk.LEFT, padx=2)

    def _toggle_theme(self):
        """Toggle theme and persist per user profile."""
        if not self.current_user:
            return

        self.theme_mode = 'dark' if self.theme_mode == 'light' else 'light'
        self.user_service.update_theme_preference(self.current_user.id, self.theme_mode)
        self.current_user.theme_preference = self.theme_mode
        self._setup_styles(self.theme_mode)
        self._create_main_ui()
    
    def _switch_profile_dialog(self):
        """Switch active profile without login/registration screens."""
        users = self.user_service.get_all_users()
        if not users:
            messagebox.showerror('No Profiles', 'No user profiles available.')
            return

        chooser = tk.Toplevel(self.root)
        chooser.title('Switch Active Profile')
        chooser.geometry('420x210')
        chooser.resizable(False, False)

        ttk.Label(chooser, text='Select Profile', style='SectionTitle.TLabel').pack(pady=(14, 8))

        options = [f"{u.name} | {u.role.replace('_', ' ').title()} | {u.location}" for u in users]
        selected = tk.StringVar(value=options[0])

        combo = ttk.Combobox(chooser, textvariable=selected, values=options, state='readonly', width=50)
        combo.pack(pady=8, padx=16)

        def apply_profile():
            idx = options.index(selected.get())
            user = users[idx]
            chooser.destroy()
            self._activate_user(user)

        ttk.Button(chooser, text='Activate Profile', command=apply_profile, style='Primary.TButton').pack(pady=16)

    def _open_alarm_profile_dialog(self):
        """Admin runtime control for selecting alarm siren profile."""
        if not self.current_user or self.current_user.role not in {'community_security', 'government_security'}:
            messagebox.showwarning('Access Denied', 'Only security administrators can change alarm profile settings.')
            return

        dialog = tk.Toplevel(self.root)
        dialog.title('Alarm Siren Profile Settings')
        dialog.geometry('520x360')
        dialog.resizable(False, False)

        ttk.Label(dialog, text='Alarm Siren Profiles', style='SectionTitle.TLabel').pack(anchor='w', padx=14, pady=(14, 8))

        current_profile = self.alarm_engine.get_alarm_profile()
        profiles = self.alarm_engine.get_available_alarm_profiles()
        profile_keys = [p.get('key') for p in profiles if p.get('key')]
        label_map = {p['key']: p.get('label') or p['key'] for p in profiles if p.get('key')}
        desc_map = {p['key']: p.get('description') or '' for p in profiles if p.get('key')}

        selector_row = ttk.Frame(dialog)
        selector_row.pack(fill=tk.X, padx=14, pady=(2, 8))

        ttk.Label(selector_row, text='Profile:').pack(side=tk.LEFT)
        selected_profile = tk.StringVar(value=current_profile if current_profile in label_map else (profile_keys[0] if profile_keys else 'classic'))

        options = [f"{label_map.get(key, key)} ({key})" for key in profile_keys]
        option_to_key = {f"{label_map.get(key, key)} ({key})": key for key in profile_keys}
        default_option = f"{label_map.get(selected_profile.get(), selected_profile.get())} ({selected_profile.get()})"

        profile_combo = ttk.Combobox(selector_row, values=options, state='readonly', width=40)
        profile_combo.set(default_option)
        profile_combo.pack(side=tk.LEFT, padx=(8, 0))

        description_var = tk.StringVar(value=desc_map.get(selected_profile.get(), ''))
        ttk.Label(dialog, text='Profile Character:', style='Subtle.TLabel').pack(anchor='w', padx=14, pady=(8, 2))
        ttk.Label(dialog, textvariable=description_var, wraplength=486, justify=tk.LEFT).pack(anchor='w', padx=14)

        status_var = tk.StringVar(value=f'Current runtime profile: {label_map.get(current_profile, current_profile)}')
        ttk.Label(dialog, textvariable=status_var, style='Subtle.TLabel', wraplength=486).pack(anchor='w', padx=14, pady=(14, 8))

        def sync_selection(_event=None):
            chosen = option_to_key.get(profile_combo.get(), selected_profile.get())
            if chosen:
                selected_profile.set(chosen)
            description_var.set(desc_map.get(selected_profile.get(), ''))

        profile_combo.bind('<<ComboboxSelected>>', sync_selection)

        def preview_profile():
            chosen = selected_profile.get()
            ok, msg = self.alarm_engine.set_alarm_profile(chosen)
            if not ok:
                messagebox.showwarning('Alarm Profile', msg)
                return

            self.alarm_engine.start_alarm(duration_seconds=4)
            status_var.set(f'Previewing: {label_map.get(chosen, chosen)}')

        def apply_profile():
            chosen = selected_profile.get()
            ok, msg = self.alarm_engine.set_alarm_profile(chosen)
            status_var.set(msg)
            if ok:
                messagebox.showinfo('Alarm Profile', msg)
            else:
                messagebox.showwarning('Alarm Profile', msg)

        button_row = ttk.Frame(dialog)
        button_row.pack(fill=tk.X, padx=14, pady=(12, 14))
        ttk.Button(button_row, text='Preview 4s', command=preview_profile, style='Secondary.TButton').pack(side=tk.LEFT)
        ttk.Button(button_row, text='Apply Profile', command=apply_profile, style='Primary.TButton').pack(side=tk.LEFT, padx=8)
        ttk.Button(button_row, text='Close', command=dialog.destroy, style='Secondary.TButton').pack(side=tk.LEFT)

    def _create_command_center_tab(self, parent):
        """Operations tab for high-volume monitoring and hackathon demos."""
        frame = ttk.Frame(parent, style='Main.TFrame')
        palette = self.APP_THEME.get(self.theme_mode, self.APP_THEME['light'])

        title = ttk.Label(frame, text='🚦 Command Center - Live Operations', style='SectionTitle.TLabel')
        title.pack(anchor='w', padx=16, pady=(14, 8))

        summary = tk.Text(frame, height=20, wrap=tk.WORD)
        summary.pack(fill=tk.BOTH, expand=True, padx=16, pady=(4, 10))
        summary.configure(
            bg=palette['surface_bg'],
            fg=palette['text'],
            insertbackground=palette['text'],
            relief=tk.SOLID,
            bd=1,
            highlightthickness=1,
            highlightbackground=palette['border'],
            font=('Consolas', 10)
        )

        def refresh():
            metrics = self.alert_service.get_operations_metrics()
            hotspots = self.alert_service.get_hotspots(limit=8, hours=48)
            top_types = self.alert_service.get_top_incident_types(limit=8, hours=168)

            summary.config(state=tk.NORMAL)
            summary.delete('1.0', tk.END)
            summary.insert(tk.END, 'SYSTEM METRICS\n')
            summary.insert(tk.END, '=' * 60 + '\n')
            summary.insert(tk.END, f"Total Reports: {metrics.get('total_reports', 0)}\n")
            summary.insert(tk.END, f"Pending Verification: {metrics.get('pending_reports', 0)}\n")
            summary.insert(tk.END, f"Verified: {metrics.get('verified_reports', 0)}\n")
            summary.insert(tk.END, f"Escalated to Government: {metrics.get('escalated_reports', 0)}\n")
            summary.insert(tk.END, f"Resolved: {metrics.get('resolved_reports', 0)}\n")
            avg_seconds = metrics.get('avg_verification_seconds')
            summary.insert(tk.END, f"Avg Verification Time: {round(avg_seconds, 2) if avg_seconds is not None else 'N/A'} sec\n\n")

            summary.insert(tk.END, 'SEVERITY DISTRIBUTION\n')
            summary.insert(tk.END, '=' * 60 + '\n')
            for level, qty in metrics.get('severity_distribution', {}).items():
                summary.insert(tk.END, f"{level.upper():10}: {qty}\n")

            summary.insert(tk.END, '\nHOTSPOTS (Last 48h)\n')
            summary.insert(tk.END, '=' * 60 + '\n')
            if hotspots:
                for item in hotspots:
                    summary.insert(
                        tk.END,
                        f"{item['location'][:35]:35} | reports={item['reports']:3} | severe={item['severe_reports']:3} | last={item['last_seen']}\n"
                    )
            else:
                summary.insert(tk.END, 'No hotspot data available yet.\n')

            summary.insert(tk.END, '\nTOP INCIDENT TYPES (Last 7 days)\n')
            summary.insert(tk.END, '=' * 60 + '\n')
            if top_types:
                for item in top_types:
                    summary.insert(tk.END, f"{item['incident_type'][:45]:45} | reports={item['reports']}\n")
            else:
                summary.insert(tk.END, 'No incident trends available yet.\n')

            summary.config(state=tk.DISABLED)

        def run_readiness_audit():
            import importlib
            checks = []
            required_modules = ['PIL', 'tkinterdnd2', 'reportlab']
            for module_name in required_modules:
                try:
                    importlib.import_module(module_name)
                    checks.append((f'Module: {module_name}', True))
                except Exception:
                    checks.append((f'Module: {module_name}', False))

            db_ok = self.db.fetch_one('SELECT 1') is not None
            checks.append(('Database connectivity', db_ok))

            service_ok = all([
                hasattr(self.alert_service, 'report_incident'),
                hasattr(self.alert_service, 'verify_alert'),
                hasattr(self.alert_service, 'deploy_response'),
                hasattr(self.alert_service, 'get_operations_metrics'),
            ])
            checks.append(('Core workflow services', service_ok))

            security_roles = self.user_service.get_users_by_role('community_security') + self.user_service.get_users_by_role('government_security')
            checks.append(('Security demo accounts available', len(security_roles) > 0))

            passed = sum(1 for _, ok in checks if ok)
            total = len(checks)
            score = int((passed / total) * 100) if total else 0

            summary.config(state=tk.NORMAL)
            summary.insert(tk.END, '\nHACKATHON READINESS AUDIT\n')
            summary.insert(tk.END, '=' * 60 + '\n')
            for label, ok in checks:
                summary.insert(tk.END, f"{'PASS' if ok else 'FAIL'}  {label}\n")
            summary.insert(tk.END, f'\nReadiness Score: {score}% ({passed}/{total})\n')
            summary.insert(tk.END, 'Demo Standard: report -> verify/disapprove/delete -> alarm -> deploy -> analytics -> export\n')
            summary.config(state=tk.DISABLED)

        controls = ttk.Frame(frame)
        controls.pack(fill=tk.X, padx=16, pady=(0, 14))
        ttk.Button(controls, text='Refresh Metrics', command=refresh, style='Primary.TButton').pack(side=tk.LEFT)
        ttk.Button(controls, text='Run Readiness Audit', command=run_readiness_audit, style='Secondary.TButton').pack(side=tk.LEFT, padx=8)

        refresh()
        return frame

    def _on_alert_verified_in_ui(self, alert):
        """Callback from security verification button path."""
        self._handle_verified_alert_broadcast(alert, source='ui')

    def _on_verified_alert_detected(self, alert):
        """Realtime monitor callback for all app instances."""
        self.root.after(0, lambda: self._handle_verified_alert_broadcast(alert, source='global'))

    def _on_alarm_control_change_detected(self, state: dict):
        """Realtime monitor callback for manual global alarm start/stop."""
        self.root.after(0, lambda: self._apply_global_alarm_change(state))

    def _apply_global_alarm_change(self, state: dict):
        # Do not auto-apply persisted alarm state at launch; only react to new trigger changes.
        if not self._has_seen_alarm_control_state:
            self._has_seen_alarm_control_state = True
            return

        # Desktop app should not emit siren from global remote controls.
        self.alarm_engine.apply_global_alarm_state(state, play_local_alarm=False)

        if state.get('alarm_active'):
            messagebox.showwarning(
                'Global Emergency Alarm',
                (
                    f"Global alarm is ACTIVE\n"
                    f"Severity: {(state.get('severity') or 'critical').upper()}\n"
                    f"Reason: {state.get('reason') or 'No reason provided'}"
                )
            )
        else:
            messagebox.showinfo(
                'Global Alarm Stopped',
                f"Global alarm has been stopped.\nReason: {state.get('reason') or 'No reason provided'}"
            )

    def _citizen_high_emergency_gate(self) -> tuple[bool, str]:
        """Allow citizen manual alarm control only when a high/critical emergency context exists."""
        state = self.alarm_engine.get_global_alarm_state() or {}
        state_severity = str(state.get('severity') or '').lower()
        if state.get('alarm_active') and state_severity in {'high', 'critical'}:
            return True, 'Active high emergency in progress'

        recent = self.db.fetch_one(
            """
            SELECT id, severity
            FROM alerts
            WHERE LOWER(severity) IN ('high', 'critical')
              AND (
                    LOWER(COALESCE(verification_status, 'pending')) = 'verified'
                    OR LOWER(COALESCE(status, 'pending')) IN ('verified', 'active')
                  )
              AND datetime(COALESCE(verified_at, created_at, timestamp)) > datetime('now', '-60 minutes')
            ORDER BY datetime(COALESCE(verified_at, created_at, timestamp)) DESC
            LIMIT 1
            """
        )
        if recent:
            return True, f"Recent {(recent[1] or 'high').upper()} emergency alert #{recent[0]}"

        return False, 'Citizen alarm control requires a verified HIGH or CRITICAL emergency in the past 60 minutes.'

    # Start a global alarm event with role gates, local siren, and user feedback.
    def _start_global_alarm(self):
        if not self.current_user:
            return

        is_citizen = self.current_user.role == 'citizen'
        if self.current_user.role not in {'citizen', 'community_security', 'government_security'}:
            messagebox.showerror('Access Denied', 'You are not allowed to start a global alarm.')
            return
        if is_citizen:
            allowed, reason = self._citizen_high_emergency_gate()
            if not allowed:
                messagebox.showwarning('High Emergency Required', reason)
                return

        ok, msg = self.alarm_engine.start_global_alarm(
            reason=f'Crime in progress reported by {self.current_user.name}',
            requested_by=self.current_user.id,
            severity='high' if is_citizen else 'critical',
            source='desktop-ui-citizen' if is_citizen else 'desktop-ui',
            play_local_alarm=False,
        )
        if ok:
            self.alarm_engine.start_alarm(duration_seconds=None)
            phone_audio_url = None
            if self.external_device_service:
                self.external_device_service.activate_phone_audio_broadcast(
                    {
                        'incident_type': 'Global Emergency Broadcast',
                        'location': 'NixSafety Coverage Area',
                        'description': f'Manual alarm activated by {self.current_user.name}',
                    },
                    'high' if is_citizen else 'critical',
                )
                urls = self.external_device_service.get_phone_audio_access_urls()
                if urls:
                    phone_audio_url = urls[0]
            try:
                self.voice_alert_service.speak_predefined('evacuation', is_async=True)
            except Exception:
                pass
            self._set_broadcast_status('Alarm Active', success=True)
            message = 'Alarm started locally and notifications are active.'
            if phone_audio_url:
                message += f'\n\nPhone audio link:\n{phone_audio_url}'
            messagebox.showinfo('Global Alarm', message)
        else:
            self._set_broadcast_status('Broadcast Failed', success=False, reason=msg)
            messagebox.showwarning('Global Alarm', msg)

    # Stop a global alarm event and synchronize local alarm state.
    def _stop_global_alarm(self):
        if not self.current_user:
            return

        is_citizen = self.current_user.role == 'citizen'
        if self.current_user.role not in {'citizen', 'community_security', 'government_security'}:
            messagebox.showerror('Access Denied', 'You are not allowed to stop a global alarm.')
            return
        if is_citizen:
            allowed, reason = self._citizen_high_emergency_gate()
            if not allowed:
                messagebox.showwarning('High Emergency Required', reason)
                return

        ok, msg = self.alarm_engine.stop_global_alarm(
            reason=f'Manual global alarm stop requested by {self.current_user.name}',
            requested_by=self.current_user.id,
            source='desktop-ui-citizen' if is_citizen else 'desktop-ui',
            play_local_alarm=False,
        )
        if ok:
            self.alarm_engine.stop_alarm()
            if self.external_device_service:
                self.external_device_service.deactivate_phone_audio_broadcast(
                    reason=f'Alarm cleared by {self.current_user.name}'
                )
            try:
                self.voice_alert_service.speak_predefined('all_clear', is_async=True)
            except Exception:
                pass
            self._set_broadcast_status('Alarm Cleared', success=True)
            messagebox.showinfo('Global Alarm', 'Alarm stopped locally.')
        else:
            self._set_broadcast_status('Broadcast Failed', success=False, reason=msg)
            messagebox.showwarning('Global Alarm', msg)

    def _set_broadcast_status(self, text: str, success: bool, reason: str | None = None):
        if not self._broadcast_status_label:
            return
        try:
            if not self._broadcast_status_label.winfo_exists():
                return

            label_text = text
            if not success and reason:
                short_reason = str(reason).strip()
                if len(short_reason) > 48:
                    short_reason = short_reason[:45] + '...'
                label_text = f'{text}: {short_reason}'

            self._broadcast_status_label.config(
                text=label_text,
                bg='#166534' if success else '#991b1b',
                fg='#ecfeff' if success else '#fee2e2',
            )
        except Exception:
            return

    def _get_primary_phone_audio_url(self) -> str | None:
        if not self.external_device_service:
            return None
        try:
            urls = self.external_device_service.get_phone_audio_access_urls()
            if not urls:
                return None

            # Prefer private LAN addresses so QR scans from phones work off-device.
            for candidate in urls:
                try:
                    parsed = urlparse(candidate)
                    host = parsed.hostname
                    if not host:
                        continue
                    ip = ipaddress.ip_address(host)
                    if ip.is_loopback:
                        continue
                    if ip.is_private:
                        return candidate
                except Exception:
                    # For hostname links, still avoid localhost aliases.
                    try:
                        parsed = urlparse(candidate)
                        host = (parsed.hostname or '').lower()
                        if host and host not in {'localhost', '127.0.0.1'}:
                            return candidate
                    except Exception:
                        continue

            return urls[0]
        except Exception:
            return None

    def _show_phone_broadcast_qr(self):
        if not self.current_user:
            return

        if not self.external_device_service:
            messagebox.showwarning('Phone Broadcast QR', 'Phone broadcast service is unavailable in this session.')
            return

        try:
            urls = self.external_device_service.get_phone_audio_access_urls()
        except Exception:
            urls = []

        primary = self._get_primary_phone_audio_url()
        if primary and primary in urls:
            ordered_urls = [primary] + [u for u in urls if u != primary]
        else:
            ordered_urls = list(urls)

        if not ordered_urls:
            messagebox.showwarning('Phone Broadcast QR', 'Phone broadcast link is unavailable in this session.')
            return

        url_index = {'value': 0}
        active_url = {'value': ordered_urls[0]}

        qr_window = tk.Toplevel(self.root)
        qr_window.title('Phone Broadcast QR')
        qr_window.geometry('360x470')
        qr_window.configure(bg='#f8fafc')
        qr_window.resizable(False, False)
        qr_window.transient(self.root)

        tk.Label(
            qr_window,
            text='Scan to Join Alarm Broadcast',
            font=('Segoe UI', 11, 'bold'),
            bg='#f8fafc',
            fg='#0f172a',
        ).pack(pady=(14, 8))

        qr_rendered = False
        qr_label = tk.Label(qr_window, bg='#f8fafc')
        qr_label.pack(pady=(0, 8))

        def _render_qr_for_current_url():
            current_url = active_url['value']
            try:
                qrcode = importlib.import_module('qrcode')
                from PIL import Image, ImageTk

                qr = qrcode.QRCode(version=1, box_size=8, border=2)
                qr.add_data(current_url)
                qr.make(fit=True)
                img = qr.make_image(fill_color='black', back_color='white')
                if hasattr(img, 'convert'):
                    img = img.convert('RGB')
                img = img.resize((240, 240), Image.Resampling.NEAREST)
                photo = ImageTk.PhotoImage(img)
                qr_label.configure(image=photo, text='')
                qr_label.image = photo
                return True
            except Exception:
                qr_label.configure(
                    image='',
                    text='QR library unavailable.\nUse the link below on phone devices.',
                    font=('Segoe UI', 10),
                    fg='#334155',
                )
                qr_label.image = None
                return False

        qr_rendered = _render_qr_for_current_url()

        if qr_rendered:
            tk.Label(
                qr_window,
                text='Keep this screen visible for responders to scan.',
                font=('Segoe UI', 9),
                bg='#f8fafc',
                fg='#334155',
            ).pack(pady=(0, 8))

        url_entry = tk.Entry(qr_window, font=('Consolas', 9), justify='center')
        url_entry.insert(0, active_url['value'])
        url_entry.configure(state='readonly', readonlybackground='#ffffff', fg='#0f172a')
        url_entry.pack(fill=tk.X, padx=14, pady=(4, 10))

        if len(ordered_urls) > 1:
            tk.Label(
                qr_window,
                text='If scan fails, switch to another detected network URL.',
                font=('Segoe UI', 8),
                bg='#f8fafc',
                fg='#64748b',
            ).pack(pady=(0, 6))

        def _copy_link():
            try:
                qr_window.clipboard_clear()
                qr_window.clipboard_append(active_url['value'])
                messagebox.showinfo('Phone Broadcast QR', 'Link copied to clipboard.')
            except Exception as exc:
                messagebox.showwarning('Phone Broadcast QR', f'Copy failed: {exc}')

        def _next_link():
            if len(ordered_urls) <= 1:
                return
            url_index['value'] = (url_index['value'] + 1) % len(ordered_urls)
            active_url['value'] = ordered_urls[url_index['value']]

            url_entry.configure(state='normal')
            url_entry.delete(0, tk.END)
            url_entry.insert(0, active_url['value'])
            url_entry.configure(state='readonly')
            _render_qr_for_current_url()

        btn_row = tk.Frame(qr_window, bg='#f8fafc')
        btn_row.pack(fill=tk.X, padx=14, pady=(0, 12))

        if len(ordered_urls) > 1:
            tk.Button(
                btn_row,
                text='Next URL',
                command=_next_link,
                bg='#1d4ed8',
                fg='white',
                relief=tk.FLAT,
                padx=10,
                pady=5,
                cursor='hand2',
            ).pack(side=tk.LEFT, padx=(0, 6))

        tk.Button(
            btn_row,
            text='Copy Link',
            command=_copy_link,
            bg='#0f766e',
            fg='white',
            relief=tk.FLAT,
            padx=10,
            pady=5,
            cursor='hand2',
        ).pack(side=tk.LEFT)

        tk.Button(
            btn_row,
            text='Close',
            command=qr_window.destroy,
            bg='#334155',
            fg='white',
            relief=tk.FLAT,
            padx=10,
            pady=5,
            cursor='hand2',
        ).pack(side=tk.RIGHT)

    # Route verified alerts into the right alarm profile and UI refresh behavior.
    def _handle_verified_alert_broadcast(self, alert, source: str = 'global'):
        """Apply prioritization and trigger local actions for verified alerts."""
        severity = (alert.severity or 'medium').lower()

        if severity in {'high', 'critical'}:
            self.alarm_engine.trigger_for_alert(
                alert,
                alarm_type='global' if source == 'global' else 'local',
                popup_callback=lambda title, msg: messagebox.showwarning(title, msg),
                duration_seconds=10 if severity == 'critical' else 7,
            )
        elif severity == 'medium':
            self.alarm_engine.trigger_for_alert(
                alert,
                alarm_type='notification',
                popup_callback=lambda title, msg: messagebox.showinfo(title, msg),
                duration_seconds=2,
            )
        else:
            self.alarm_engine.trigger_for_alert(alert, alarm_type='silent')

        if self.current_user:
            self._refresh_ui()

    def _simulate_emergency(self):
        """Hackathon demo mode: create, verify, alarm, and report in one flow."""
        if not self.current_user:
            return

        citizens = self.user_service.get_users_by_role('citizen')
        security_users = self.user_service.get_users_by_role('community_security')

        reporter = random.choice(citizens) if citizens else self.current_user
        verifier = random.choice(security_users) if security_users else self.current_user

        success, msg, alert_id = self.alert_service.report_incident(
            user_id=reporter.id,
            incident_type='Fire',
            description='Demo emergency simulation for full verification pipeline.',
            location=reporter.location,
            severity='high'
        )
        if not success or not alert_id:
            messagebox.showerror('Demo Mode', f'Failed to create simulation alert: {msg}')
            return

        self.notification_service.send_notification_to_role(
            alert_id,
            'community_security',
            f'DEMO: New pending alert #{alert_id} requires verification.'
        )

        def _auto_verify():
            ok, verify_msg = self.alert_service.verify_alert(
                alert_id,
                verifier.id,
                approved=True,
                note='Auto-verified by demo mode'
            )
            if ok:
                alert = self.alert_service.get_alert_by_id(alert_id)
                if alert:
                    self._handle_verified_alert_broadcast(alert, source='demo')
                    rep = self.user_service.get_user_by_id(alert.user_id)
                    rep_name = rep.name if rep else f'User ID {alert.user_id}'
                    self.government_report_service.export_txt(alert, rep_name, f'Security ID {verifier.id}')
                    self.government_report_service.export_pdf(alert, rep_name, f'Security ID {verifier.id}')

                messagebox.showinfo('Demo Mode', f'Demo flow completed. Alert #{alert_id} verified and alarm triggered.')
            else:
                messagebox.showerror('Demo Mode', f'Auto verification failed: {verify_msg}')

        self.root.after(3500, _auto_verify)
        messagebox.showinfo('Demo Mode', f'Demo alert #{alert_id} created as PENDING. Auto-verify in 3.5 seconds.')
    
    def _start_notification_thread(self):
        """Start background thread for polling notifications"""
        self.notification_thread = threading.Thread(target=self._poll_notifications, daemon=True)
        self.notification_thread.start()
    
    def _poll_notifications(self):
        """Poll for new notifications every 30 seconds (when user is logged in)"""
        import time
        
        while self.running:
            try:
                if self.current_user:
                    self.alert_service.auto_escalate_unverified(max_pending_minutes=15)
                    _ = self.notification_service.get_unread_count(self.current_user.id)
                
                time.sleep(30)  # Check every 30 seconds
            except Exception as e:
                print(f"[ERROR] Notification polling error: {e}")
    
    # Gracefully stop runtime workers and close persistent resources on exit.
    def _cleanup(self):
        """Cleanup resources"""
        self.running = False
        self.realtime_monitor.stop()
        self.alarm_engine.stop_alarm()
        if self.db:
            self.db.close()
    
    def on_closing(self):
        """Handle window close event"""
        if messagebox.askokcancel("Quit", "Do you want to exit the application?"):
            self._cleanup()
            self.root.destroy()


def main():
    """Main entry point"""
    # Normalize interpreter/environment before creating GUI.
    _maybe_reexec_in_project_venv()

    lock_ok, lock_msg = _acquire_single_instance_lock()
    if not lock_ok:
        print(lock_msg)
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showwarning('Already Running', lock_msg)
            root.destroy()
        except Exception:
            pass
        return

    loaded, error_message = _preload_required_modules()
    if not loaded:
        startup_help = (
            f"{error_message}\n\n"
            f"Python executable in use:\n{sys.executable}\n\n"
            "Try one of these fixes:\n"
            "1) Install dependencies into this Python:\n"
            "   python -m pip install -r requirements.txt\n"
            "2) Run with project virtual environment:\n"
            "   .venv\\Scripts\\python.exe app.py\n"
            "3) Use the launcher:\n"
            "   Start_NixSafety_Desktop.bat"
        )
        print(startup_help)
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror('Startup Error', startup_help)
            root.destroy()
        except Exception:
            pass
        raise RuntimeError(startup_help)

    # Build and run GUI with crash handling for IDE and double-click launches.
    try:
        root = TkinterDnD.Tk() if HAS_TK_DND else tk.Tk()
        app = EmergencyAlertApp(root)
        root.protocol("WM_DELETE_WINDOW", app.on_closing)
        root.mainloop()
    except Exception as exc:
        fatal_text = (
            f"Startup crashed with error:\n{exc}\n\n"
            f"Python: {sys.executable}\n"
            f"Working directory: {Path.cwd()}\n"
            f"A detailed trace may be available in terminal and startup_error.log"
        )
        _write_startup_error_log(fatal_text)
        print(f"[ERROR] {fatal_text}")
        try:
            fallback_root = tk.Tk()
            fallback_root.withdraw()
            messagebox.showerror('Startup Crash', fatal_text)
            fallback_root.destroy()
        except Exception:
            pass
        raise
    finally:
        _release_single_instance_lock()


if __name__ == "__main__":
    main()
