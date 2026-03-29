"""
Dashboard UI Module
Handles analytics and statistics display
"""

import tkinter as tk
from tkinter import ttk, messagebox
from services import AlertService, UserService, NotificationService
from collections import Counter
from datetime import datetime

class DashboardUI:
    """Dashboard analytics interface"""

    ROLE_THEME = {
        'citizen': {
            'accent': '#0e7c86',
            'hero_subtle': '#c7eef0',
            'panel': '#eafbf9',
            'panel_alt': '#ddf4f2',
            'card': '#ffffff',
            'card_border': '#9fd5cf',
            'text': '#0b3a3d',
            'badge_bg': '#0b5d65',
            'badge_fg': '#e6fffb'
        },
        'community_security': {
            'accent': '#b42318',
            'hero_subtle': '#ffd9d2',
            'panel': '#fff4f2',
            'panel_alt': '#ffe7e2',
            'card': '#ffffff',
            'card_border': '#f6b5a8',
            'text': '#5a1a14',
            'badge_bg': '#7f1d1d',
            'badge_fg': '#fee2e2'
        },
        'government_security': {
            'accent': '#163d8f',
            'hero_subtle': '#c8d8ff',
            'panel': '#e7eefc',
            'panel_alt': '#d6e2fb',
            'card': '#f9fbff',
            'card_border': '#9db5ec',
            'text': '#112a57',
            'badge_bg': '#0f2b6b',
            'badge_fg': '#dbe8ff'
        }
    }

    ACTION_COLORS = {
        'success': '#0f766e',
        'success_active': '#115e59',
        'danger': '#b42318',
        'danger_active': '#7f1d1d',
    }
    
    def __init__(self, alert_service: AlertService, 
                 user_service: UserService,
                 notification_service: NotificationService,
                 alarm_engine=None,
                 voice_alert_service=None):
        """
        Initialize dashboard UI
        
        Args:
            alert_service: AlertService instance
            user_service: UserService instance
            notification_service: NotificationService instance
            alarm_engine: Optional AlarmEngine instance for triggering alarms on verification
        """
        self.alert_service = alert_service
        self.user_service = user_service
        self.notification_service = notification_service
        self.alarm_engine = alarm_engine
        self.voice_alert_service = voice_alert_service
        self.current_user = None
        self.current_theme = self.ROLE_THEME['citizen']
    
    def create_dashboard_ui(self, parent, user) -> tk.Frame:
        """
        Create dashboard UI frame
        
        Args:
            parent: Parent widget
            user: Current logged-in user
            
        Returns:
            Frame with dashboard widgets
        """
        self.current_user = user

        dashboard_frame = ttk.Frame(parent, style='Main.TFrame')

        role_title = {
            'citizen': 'Citizen Dashboard',
            'community_security': 'Community Security Dashboard',
            'government_security': 'Government Security Dashboard'
        }.get(user.role, 'Emergency Alert Dashboard')

        theme = self.ROLE_THEME.get(user.role, self.ROLE_THEME['citizen'])
        self.current_theme = theme
        self._ensure_role_button_style(user.role, theme)

        hero = tk.Frame(dashboard_frame, bg=theme['accent'])
        hero.pack(fill=tk.X, padx=18, pady=(18, 12))

        tk.Label(
            hero,
            text=f"📊 {role_title}",
            font=("Segoe UI", 16, "bold"),
            bg=theme['accent'],
            fg="#ffffff",
            padx=14,
            pady=10
        ).pack(side=tk.LEFT)

        tk.Label(
            hero,
            text=f"Live: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            font=("Segoe UI", 10),
            bg=theme['accent'],
            fg=theme['hero_subtle'],
            padx=14
        ).pack(side=tk.RIGHT)

        if user.role == 'government_security':
            command_badge = tk.Label(
                hero,
                text='National Command View',
                font=("Segoe UI", 9, "bold"),
                bg=theme['badge_bg'],
                fg=theme['badge_fg'],
                padx=10,
                pady=4
            )
            command_badge.pack(side=tk.RIGHT, padx=(0, 12), pady=8)

        stats_frame = tk.Frame(dashboard_frame, bg=theme['panel_alt'])
        stats_frame.pack(fill=tk.X, padx=18, pady=(4, 14))

        total_alerts = self.alert_service.get_alert_count()
        total_users = self.user_service.get_user_count()
        most_common = None
        user_notifications = 0
        pending_verify = 0
        escalated_total = 0
        total_reported = 0

        if user.role == 'community_security':
            pending_verify = self.alert_service.get_pending_verification_count()
            escalated_total = self.alert_service.get_escalated_alert_count()
        elif user.role == 'government_security':
            total_reported = self.alert_service.get_total_reported_count()
            user_notifications = self.notification_service.get_unread_count(user.id)
        else:
            user_notifications = self.notification_service.get_unread_count(user.id)
            most_common = self.alert_service.get_most_common_incident_type()

        self._create_stat_card(stats_frame, "Total Active Alerts", str(total_alerts), "🚨", theme)
        self._create_stat_card(stats_frame, "Total Users", str(total_users), "👥", theme)
        if user.role == 'community_security':
            self._create_stat_card(stats_frame, "Pending Verification", str(pending_verify), "🛡️", theme)
            self._create_stat_card(stats_frame, "Escalated to Govt", str(escalated_total), "🏛️", theme)
        elif user.role == 'government_security':
            self._create_stat_card(stats_frame, "All Reported Issues", str(total_reported), "🗂️", theme)
            self._create_stat_card(stats_frame, "Your Notifications", str(user_notifications), "🔔", theme)
        else:
            self._create_stat_card(stats_frame, "Your Notifications", str(user_notifications), "🔔", theme)
            self._create_stat_card(stats_frame, "Most Common", most_common or "N/A", "📍", theme)

        actions_frame = tk.Frame(
            dashboard_frame,
            bg=theme['panel'],
            bd=0,
            highlightthickness=1,
            highlightbackground=theme['card_border']
        )
        actions_frame.pack(fill=tk.X, padx=18, pady=(0, 12))

        tk.Label(
            actions_frame,
            text="⚡ Quick Actions",
            font=("Segoe UI", 11, "bold"),
            bg=theme['panel'],
            fg=theme['text'],
            padx=10,
            pady=8
        ).pack(anchor='w')

        action_buttons_grid = ttk.Frame(actions_frame)
        action_buttons_grid.pack(fill=tk.X, padx=10, pady=(0, 10))
        action_buttons_grid.columnconfigure(0, weight=1)
        action_buttons_grid.columnconfigure(1, weight=1)

        role_button_style = 'Government.TButton' if user.role == 'government_security' else 'Primary.TButton'
        action_items = []
        if user.role == 'citizen':
            action_items = [
                ("📱 Report Now", lambda: self._quick_action("Go to Report Incident tab to submit a new report."), 'Primary.TButton'),
                ("📍 Nearby Alerts", lambda: self._quick_action("View recent alerts in your area from your location."), 'Primary.TButton'),
                ("🛡️ Safety Tips", lambda: self._quick_action("1. Stay alert\n2. Follow official guidance\n3. Help neighbors in need\n4. Report emergencies quickly"), 'Primary.TButton'),
            ]
        elif user.role == 'community_security':
            action_items = [
                ("✅ Verify Pending", lambda: self._show_verification_queue(user), 'Primary.TButton'),
                ("🎯 Priority Queue", lambda: self._show_priority_queue(user), 'Primary.TButton'),
                ("📤 Escalate to Government", lambda: self._quick_action("Review verified incidents and escalate to government security."), 'Primary.TButton'),
                ("🔔 Broadcast Alert", lambda: self._quick_action("Send verified alert notifications to all affected citizens."), 'Primary.TButton'),
            ]
        else:
            action_items = [
                ("🚨 Emergency Response", lambda: self._show_government_queue(user), role_button_style),
                ("🎯 Priority Queue", lambda: self._show_priority_queue(user), role_button_style),
                ("📊 Generate Report", lambda: self._quick_action("Export incident reports for official government records."), role_button_style),
                ("📈 Analytics", lambda: self._quick_action("View incident trends and community safety statistics."), role_button_style),
            ]

        for idx, (label, cmd, btn_style) in enumerate(action_items):
            row = idx // 2
            col = idx % 2
            ttk.Button(action_buttons_grid, text=label, command=cmd, style=btn_style).grid(
                row=row,
                column=col,
                sticky='ew',
                padx=6,
                pady=5,
            )

        analysis_frame = ttk.LabelFrame(dashboard_frame, text="Alert Analysis", padding="15", style='Card.TLabelframe')
        analysis_frame.pack(fill=tk.BOTH, expand=True, padx=18, pady=10)

        notebook = ttk.Notebook(analysis_frame)
        notebook.pack(fill=tk.BOTH, expand=True)

        lazy_sections: list[dict] = []

        def add_lazy_section(title: str, builder):
            frame = ttk.Frame(notebook)
            notebook.add(frame, text=title)
            lazy_sections.append({'frame': frame, 'builder': builder, 'loaded': False})

        def load_section(index: int):
            if index < 0 or index >= len(lazy_sections):
                return
            section = lazy_sections[index]
            if section.get('loaded'):
                return
            try:
                section['builder'](section['frame'])
            except Exception as exc:
                tk.Label(
                    section['frame'],
                    text=f"Failed to load this panel: {exc}",
                    fg='#991b1b',
                    bg='#fef2f2',
                    justify=tk.LEFT
                ).pack(fill=tk.X, padx=12, pady=12)
            section['loaded'] = True

        def on_tab_changed(_event=None):
            try:
                idx = int(notebook.index(notebook.select()))
            except Exception:
                return
            load_section(idx)

        add_lazy_section("By Incident Type", self._create_type_chart)
        add_lazy_section("By Severity", self._create_severity_chart)
        add_lazy_section("Recent Activity", self._create_time_analysis)
        add_lazy_section("Top Locations", self._create_location_chart)
        add_lazy_section("Real-time Alert Experience", lambda frame: self._create_realtime_alert_experience_panel(frame, user))

        if user.role == 'citizen':
            add_lazy_section("Personal Safety Insights", lambda frame: self._create_citizen_advanced_panel(frame, user))
        elif user.role == 'community_security':
            add_lazy_section("Verification SLA", self._create_community_security_advanced_panel)
        elif user.role == 'government_security':
            add_lazy_section("Deployment Readiness", self._create_government_advanced_panel)

        notebook.bind('<<NotebookTabChanged>>', on_tab_changed)
        parent.after(120, lambda: load_section(0))

        return dashboard_frame

    def _ensure_role_button_style(self, role: str, theme: dict):
        """Define role-specific action button styling without affecting global primary buttons."""
        style = ttk.Style()
        if role == 'government_security':
            style.configure(
                'Government.TButton',
                font=('Segoe UI', 10, 'bold'),
                background=theme['accent'],
                foreground='#ffffff',
                borderwidth=0,
                padding=(12, 7)
            )
            style.map('Government.TButton', background=[('active', '#0f2f73')])

    def _create_stat_card(self, parent, label, value, icon, theme):
        """Create a statistics card."""
        card = tk.Frame(parent, bg=theme['card'], highlightthickness=1, highlightbackground=theme['card_border'])
        card.pack(side=tk.LEFT, padx=8, fill=tk.BOTH, expand=True)

        tk.Label(
            card,
            text=f"{icon} {label}",
            font=("Segoe UI", 10, "bold"),
            bg=theme['card'],
            fg=theme['text'],
            pady=8
        ).pack()

        tk.Label(
            card,
            text=value,
            font=("Segoe UI", 22, "bold"),
            bg=theme['card'],
            fg=theme['accent'],
            pady=6
        ).pack()

    def _quick_action(self, message: str):
        messagebox.showinfo("Quick Action", message)

    def _notify_security_dashboards_update(self, alert_id: int, action: str, actor_name: str):
        """Broadcast queue-change updates so community and government dashboards stay aligned."""
        if not self.notification_service:
            return

        event_text = f"Alert #{alert_id} {action} by {actor_name}. Refresh queue for latest state."
        for role in ('community_security', 'government_security'):
            try:
                self.notification_service.send_notification_to_role(alert_id, role, event_text)
            except Exception:
                continue

    def _create_scrollable_text(self, parent, height=15, width=50):
        frame = ttk.Frame(parent)
        frame.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        scroll = ttk.Scrollbar(frame)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        theme = self.current_theme or self.ROLE_THEME['citizen']
        text_widget = tk.Text(
            frame,
            height=height,
            width=width,
            yscrollcommand=scroll.set,
            bg=theme['card'],
            fg=theme['text'],
            insertbackground=theme['text'],
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=theme['card_border'],
            wrap=tk.WORD
        )
        text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.config(command=text_widget.yview)

        def _on_wheel(event):
            delta = -1 if event.delta > 0 else 1
            text_widget.yview_scroll(delta, 'units')
            return 'break'

        text_widget.bind('<MouseWheel>', _on_wheel)
        return text_widget

    def _show_priority_queue(self, user):
        queue = self.alert_service.get_priority_queue(limit=40, unassigned_only=False)

        window = tk.Toplevel()
        window.title("Priority Queue Control")
        window.geometry("980x580")

        tk.Label(
            window,
            text=f"🎯 Priority Queue Control | Active Profile: {user.name}",
            font=("Segoe UI", 11, "bold"),
            pady=8,
        ).pack()

        table_wrap = ttk.Frame(window)
        table_wrap.pack(fill=tk.BOTH, expand=True, padx=10, pady=8)

        columns = ("ID", "Priority", "Severity", "Age(min)", "Type", "Location", "Status", "Assigned")
        tree = ttk.Treeview(table_wrap, columns=columns, show='headings', height=20)
        for col, width in (("ID", 50), ("Priority", 80), ("Severity", 90), ("Age(min)", 80), ("Type", 150), ("Location", 220), ("Status", 120), ("Assigned", 120)):
            tree.heading(col, text=col)
            tree.column(col, width=width)

        scroll = ttk.Scrollbar(table_wrap, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)

        def load_queue():
            for item in tree.get_children():
                tree.delete(item)
            for item in self.alert_service.get_priority_queue(limit=40, unassigned_only=False):
                tree.insert('', tk.END, values=(
                    item['id'],
                    item['priority_score'],
                    item['severity'].upper(),
                    item['age_minutes'],
                    item['incident_type'],
                    item['location'],
                    (item['status'] or '').upper(),
                    item['assigned_to'] if item['assigned_to'] else 'UNASSIGNED',
                ))

        action_bar = ttk.Frame(window)
        action_bar.pack(fill=tk.X, padx=10, pady=(0, 10))

        def _selected_alert_id():
            selected = tree.selection()
            if not selected:
                return None
            return int(tree.item(selected[0])['values'][0])

        def claim_selected():
            alert_id = _selected_alert_id()
            if not alert_id:
                messagebox.showwarning("Select Alert", "Please select an alert from the queue.")
                return
            ok, msg = self.alert_service.claim_alert(alert_id, user.id)
            if ok:
                messagebox.showinfo("Claim Alert", msg)
                load_queue()
            else:
                messagebox.showerror("Claim Alert", msg)

        def release_selected():
            alert_id = _selected_alert_id()
            if not alert_id:
                messagebox.showwarning("Select Alert", "Please select an alert from the queue.")
                return
            ok, msg = self.alert_service.release_alert(alert_id, user.id)
            if ok:
                messagebox.showinfo("Release Alert", msg)
                load_queue()
            else:
                messagebox.showerror("Release Alert", msg)

        ttk.Button(action_bar, text="Claim", command=claim_selected, style='Primary.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(action_bar, text="Release", command=release_selected, style='Primary.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(action_bar, text="Refresh", command=load_queue, style='Primary.TButton').pack(side=tk.LEFT, padx=5)

        load_queue()
    
    def _create_type_chart(self, parent):
        """Create incident type distribution chart"""
        all_alerts = self.alert_service.get_all_alerts()
        
        if not all_alerts:
            ttk.Label(parent, text="No alerts to display").pack(pady=20)
            return
        
        # Count incident types
        type_counts = Counter(a.incident_type for a in all_alerts)
        
        # Create text visualization
        text_widget = self._create_scrollable_text(parent, height=15, width=50)
        
        text_widget.insert(tk.END, "Incident Type Distribution\n")
        text_widget.insert(tk.END, "=" * 40 + "\n\n")
        
        max_count = max(type_counts.values()) if type_counts else 1
        
        for incident_type, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
            bar_length = int((count / max_count) * 30) if max_count > 0 else 0
            bar = "█" * bar_length
            percentage = (count / len(all_alerts)) * 100
            text_widget.insert(tk.END, f"{incident_type:20} {bar:30} {count:3} ({percentage:5.1f}%)\n")
        
        text_widget.config(state=tk.DISABLED)
    
    def _create_severity_chart(self, parent):
        """Create severity distribution chart"""
        all_alerts = self.alert_service.get_all_alerts()
        
        if not all_alerts:
            ttk.Label(parent, text="No alerts to display").pack(pady=20)
            return
        
        # Count severities
        severity_counts = Counter(a.severity for a in all_alerts)
        
        severity_order = ['low', 'medium', 'high', 'critical']
        
        text_widget = self._create_scrollable_text(parent, height=12, width=50)
        
        text_widget.insert(tk.END, "Severity Distribution\n")
        text_widget.insert(tk.END, "=" * 40 + "\n\n")
        
        max_count = max(severity_counts.values()) if severity_counts else 1
        
        for severity in severity_order:
            count = severity_counts.get(severity, 0)
            bar_length = int((count / max_count) * 30) if max_count > 0 else 0
            bar = "█" * bar_length
            percentage = (count / len(all_alerts)) * 100 if len(all_alerts) > 0 else 0
            text_widget.insert(tk.END, f"{severity.upper():10} {bar:30} {count:3} ({percentage:5.1f}%)\n")
        
        text_widget.config(state=tk.DISABLED)
    
    def _create_time_analysis(self, parent):
        """Create time-based analysis"""
        text_widget = self._create_scrollable_text(parent, height=15, width=50)
        
        text_widget.insert(tk.END, "Recent Activity (Last 24 Hours)\n")
        text_widget.insert(tk.END, "=" * 40 + "\n\n")
        
        # Get alerts from different time periods
        alerts_1h = self.alert_service.get_recent_alerts(1)
        alerts_6h = self.alert_service.get_recent_alerts(6)
        alerts_24h = self.alert_service.get_recent_alerts(24)
        
        text_widget.insert(tk.END, f"Last 1 hour:   {len(alerts_1h):3} alerts\n")
        text_widget.insert(tk.END, f"Last 6 hours:  {len(alerts_6h):3} alerts\n")
        text_widget.insert(tk.END, f"Last 24 hours: {len(alerts_24h):3} alerts\n\n")
        
        text_widget.insert(tk.END, "Latest 10 Alerts:\n")
        text_widget.insert(tk.END, "-" * 40 + "\n")
        
        recent = self.alert_service.get_all_alerts(limit=10)
        for alert in recent:
            timestamp = alert.timestamp[:16] if alert.timestamp else "N/A"
            text_widget.insert(tk.END, 
                f"{timestamp} | {alert.incident_type:20} | {alert.location}\n")
        
        text_widget.config(state=tk.DISABLED)
    
    def _create_location_chart(self, parent):
        """Create top locations chart"""
        all_alerts = self.alert_service.get_all_alerts()
        
        if not all_alerts:
            ttk.Label(parent, text="No alerts to display").pack(pady=20)
            return
        
        # Count locations
        location_counts = Counter(a.location for a in all_alerts)
        
        text_widget = self._create_scrollable_text(parent, height=15, width=50)
        
        text_widget.insert(tk.END, "Top 15 Alert Locations\n")
        text_widget.insert(tk.END, "=" * 50 + "\n\n")
        
        max_count = max(location_counts.values()) if location_counts else 1
        
        for location, count in location_counts.most_common(15):
            bar_length = int((count / max_count) * 25) if max_count > 0 else 0
            bar = "█" * bar_length
            percentage = (count / len(all_alerts)) * 100
            text_widget.insert(tk.END, f"{location:25} {bar:25} {count:2} ({percentage:5.1f}%)\n")
        
        text_widget.config(state=tk.DISABLED)

    def _create_realtime_alert_experience_panel(self, parent, user):
        """Shared live command panel with modern visual cues and creative sound controls."""
        theme = self.current_theme or self.ROLE_THEME['citizen']

        shell = tk.Frame(parent, bg=theme['panel'])
        shell.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        hero = tk.Frame(shell, bg=theme['accent'], padx=12, pady=10)
        hero.pack(fill=tk.X)

        tk.Label(
            hero,
            text='⚡ Live Sentinel',
            font=('Segoe UI', 13, 'bold'),
            bg=theme['accent'],
            fg='white'
        ).pack(side=tk.LEFT)

        clock_var = tk.StringVar(value=f"Session: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        tk.Label(
            hero,
            textvariable=clock_var,
            font=('Segoe UI', 9),
            bg=theme['accent'],
            fg=theme['hero_subtle']
        ).pack(side=tk.RIGHT)

        metrics = tk.Frame(shell, bg=theme['panel'])
        metrics.pack(fill=tk.X, pady=(10, 8))

        active_var = tk.StringVar(value='Active Alerts: --')
        pending_var = tk.StringVar(value='Pending Verification: --')
        alarm_var = tk.StringVar(value='Alarm State: UNKNOWN')

        for text_var in (active_var, pending_var, alarm_var):
            card = tk.Frame(metrics, bg=theme['card'], highlightthickness=1, highlightbackground=theme['card_border'])
            card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)
            tk.Label(
                card,
                textvariable=text_var,
                font=('Segoe UI', 10, 'bold'),
                bg=theme['card'],
                fg=theme['text'],
                pady=8,
            ).pack(anchor='center')

        command_row = tk.Frame(shell, bg=theme['panel'])
        command_row.pack(fill=tk.X, pady=(4, 8))

        pulse_canvas = tk.Canvas(command_row, width=18, height=18, bg=theme['panel'], highlightthickness=0)
        pulse_canvas.pack(side=tk.LEFT, padx=(0, 8))
        pulse_dot = pulse_canvas.create_oval(3, 3, 15, 15, fill='#9ca3af', outline='')

        feed_status_var = tk.StringVar(value='Live feed initializing...')
        tk.Label(
            command_row,
            textvariable=feed_status_var,
            font=('Segoe UI', 10),
            bg=theme['panel'],
            fg=theme['text']
        ).pack(side=tk.LEFT)

        controls = ttk.Frame(shell)
        controls.pack(fill=tk.X, pady=(0, 8))

        live_refresh_var = tk.BooleanVar(value=False)
        refresh_job = {'id': None}

        feed_list = tk.Listbox(
            shell,
            height=12,
            bg=theme['card'],
            fg=theme['text'],
            selectbackground=theme['accent'],
            selectforeground='white',
            highlightthickness=1,
            highlightbackground=theme['card_border'],
            bd=0,
            font=('Consolas', 10),
        )
        feed_list.pack(fill=tk.BOTH, expand=True)

        pulse_state = {'on': False}

        def run_creative_burst():
            if not self.alarm_engine:
                messagebox.showwarning('Creative Alert', 'Alarm engine unavailable in this session.')
                return

            actor = self.current_user.name if self.current_user else user.name
            ok, msg = self.alarm_engine.start_global_alarm(
                reason=f'Creative dashboard alert test by {actor}',
                requested_by=user.id,
                severity='high',
                source='dashboard_live',
                play_local_alarm=True,
            )
            if ok:
                parent.after(4500, lambda: self.alarm_engine.stop_global_alarm(
                    reason='Creative dashboard alert test auto-stop',
                    requested_by=user.id,
                    source='dashboard_live',
                    play_local_alarm=True,
                ))
            messagebox.showinfo('Creative Alert System', msg)

        ttk.Button(
            controls,
            text='🎵 Creative Siren Burst',
            command=run_creative_burst,
            style='Primary.TButton'
        ).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(
            controls,
            text='🩺 One-Click Diagnostics',
            command=lambda: self._show_realtime_diagnostics_panel(parent),
            style='Secondary.TButton'
        ).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(
            controls,
            text='🔄 Refresh Live Feed',
            command=lambda: refresh_panel(force=True),
            style='Secondary.TButton'
        ).pack(side=tk.LEFT)

        ttk.Checkbutton(
            controls,
            text='Auto-refresh',
            variable=live_refresh_var,
            command=lambda: toggle_live_refresh(),
        ).pack(side=tk.RIGHT)

        def cancel_live_refresh():
            if refresh_job['id'] is not None:
                try:
                    shell.after_cancel(refresh_job['id'])
                except Exception:
                    pass
                refresh_job['id'] = None

        def schedule_live_refresh(delay_ms: int):
            cancel_live_refresh()
            if not live_refresh_var.get():
                return
            try:
                refresh_job['id'] = shell.after(delay_ms, refresh_panel)
            except Exception:
                refresh_job['id'] = None

        def toggle_live_refresh():
            if live_refresh_var.get():
                refresh_panel(force=True)
                schedule_live_refresh(5000)
            else:
                cancel_live_refresh()
                feed_status_var.set('Live sync: Manual mode (auto-refresh off)')

        def refresh_panel(force: bool = False):
            if not parent.winfo_exists():
                return

            clock_var.set(f"Session: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            active_alerts = self.alert_service.get_alert_count()
            pending = len(self.alert_service.get_alerts_for_verification())
            active_var.set(f'Active Alerts: {active_alerts}')
            pending_var.set(f'Pending Verification: {pending}')

            alarm_active = False
            alarm_severity = 'N/A'
            if self.alarm_engine:
                state = self.alarm_engine.get_global_alarm_state() or {}
                alarm_active = bool(state.get('alarm_active'))
                alarm_severity = str(state.get('severity') or 'N/A').upper()

            alarm_var.set(f"Alarm State: {'ACTIVE' if alarm_active else 'STANDBY'} ({alarm_severity})")
            pulse_state['on'] = not pulse_state['on']
            pulse_color = '#dc2626' if alarm_active and pulse_state['on'] else ('#f59e0b' if alarm_active else '#16a34a')
            pulse_canvas.itemconfig(pulse_dot, fill=pulse_color)

            feed_list.delete(0, tk.END)
            recent_alerts = self.alert_service.get_all_alerts(limit=12)
            if not recent_alerts:
                feed_list.insert(tk.END, 'No incidents reported yet. Live feed is monitoring all channels.')
            else:
                for alert in recent_alerts:
                    state_text = (alert.status or 'new').upper()
                    severity_text = (alert.severity or 'medium').upper()
                    when = (alert.timestamp or 'unknown time')[:16]
                    feed_list.insert(
                        tk.END,
                        f"[{when}] {severity_text:<8} {state_text:<10} {alert.incident_type} @ {alert.location}"
                    )

            feed_status_var.set(
                f"Live sync: {'ALARM ACTIVE' if alarm_active else 'Monitoring'} | Auto-refresh every 2s"
            )

            if force:
                return

            if live_refresh_var.get():
                next_interval_ms = 2500 if alarm_active else 5000
                feed_status_var.set(
                    f"Live sync: {'ALARM ACTIVE' if alarm_active else 'Monitoring'} | Auto-refresh every {next_interval_ms // 1000}s"
                )
                schedule_live_refresh(next_interval_ms)
            else:
                feed_status_var.set(
                    f"Live sync: {'ALARM ACTIVE' if alarm_active else 'Monitoring'} | Manual mode"
                )

        shell.bind('<Destroy>', lambda _e: cancel_live_refresh())
        refresh_panel(force=True)

    def _show_realtime_diagnostics_panel(self, parent):
        """Show one-panel diagnostics for voice and local alarm readiness."""
        window = tk.Toplevel(parent)
        window.title('Realtime Diagnostics Panel')
        window.geometry('760x460')

        ttk.Label(
            window,
            text='🩺 Realtime Diagnostics',
            style='SectionTitle.TLabel'
        ).pack(anchor='w', padx=12, pady=(12, 6))

        summary_var = tk.StringVar(value='Collecting diagnostics...')
        ttk.Label(window, textvariable=summary_var, style='Subtle.TLabel').pack(anchor='w', padx=12, pady=(0, 8))

        panel = tk.Text(window, wrap=tk.WORD, height=20)
        panel.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 10))

        def render():
            panel.config(state=tk.NORMAL)
            panel.delete('1.0', tk.END)

            voice_engine = 'Unavailable'
            voice_speaking = False
            voice_error = ''
            if self.voice_alert_service:
                try:
                    voice_engine = self.voice_alert_service.get_engine_name()
                    voice_speaking = bool(self.voice_alert_service.is_speaking())
                    voice_error = self.voice_alert_service.get_last_error() or ''
                except Exception as exc:
                    voice_error = str(exc)

            panel.insert(tk.END, 'VOICE ENGINE STATE\n')
            panel.insert(tk.END, '=' * 64 + '\n')
            panel.insert(tk.END, f'Engine: {voice_engine}\n')
            panel.insert(tk.END, f'Speaking: {"YES" if voice_speaking else "NO"}\n')
            panel.insert(tk.END, f'Last Voice Error: {voice_error or "None"}\n\n')

            panel.insert(tk.END, 'LOCAL ALARM READINESS\n')
            panel.insert(tk.END, '=' * 64 + '\n')
            panel.insert(tk.END, f'Alarm Engine Available: {"YES" if self.alarm_engine else "NO"}\n')
            panel.insert(tk.END, 'Transport: Local desktop alarm and in-app notifications\n')
            panel.insert(tk.END, 'External wireless transport: removed\n')

            summary_var.set(
                f'Voice={voice_engine} | Alarm Engine={"READY" if self.alarm_engine else "UNAVAILABLE"}'
            )
            panel.config(state=tk.DISABLED)

        btn_row = ttk.Frame(window)
        btn_row.pack(fill=tk.X, padx=12, pady=(0, 12))
        ttk.Button(btn_row, text='Refresh Diagnostics', command=render, style='Secondary.TButton').pack(side=tk.LEFT)
        ttk.Button(btn_row, text='Close', command=window.destroy, style='Primary.TButton').pack(side=tk.RIGHT)

        render()

    def _create_citizen_advanced_panel(self, parent, user):
        alerts = [a for a in self.alert_service.get_all_alerts(limit=200) if a.user_id == user.id]
        risk_map = {'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
        if alerts:
            avg_risk = sum(risk_map.get((a.severity or 'medium').lower(), 2) for a in alerts) / len(alerts)
            safety_score = max(0, int(round(100 - (avg_risk * 16))))
            verified_ratio = int(round((sum(1 for a in alerts if (a.verification_status or '').lower() == 'verified') / len(alerts)) * 100))
        else:
            safety_score = 100
            verified_ratio = 0

        text_widget = self._create_scrollable_text(parent, height=16, width=56)
        text_widget.insert(tk.END, "Citizen Safety Insights\n")
        text_widget.insert(tk.END, "=" * 48 + "\n\n")
        text_widget.insert(tk.END, f"Personal Safety Score: {safety_score}%\n")
        text_widget.insert(tk.END, f"Report Verification Rate: {verified_ratio}%\n")
        text_widget.insert(tk.END, f"Total Reports Logged: {len(alerts)}\n\n")
        text_widget.insert(tk.END, "Recommended Next Actions:\n")
        text_widget.insert(tk.END, "- Keep report descriptions specific with landmarks\n")
        text_widget.insert(tk.END, "- Upload clear photos when safe to do so\n")
        text_widget.insert(tk.END, "- Use precise street and zip details for dispatch\n")
        text_widget.config(state=tk.DISABLED)

    def _create_community_security_advanced_panel(self, parent):
        alerts = self.alert_service.get_all_alerts(limit=300)
        pending = [a for a in alerts if (a.verification_status or 'pending').lower() == 'pending']
        verified = [a for a in alerts if (a.verification_status or '').lower() == 'verified']
        escalated = [a for a in alerts if bool(a.escalated_to_government)]
        conversion = int(round((len(escalated) / len(verified)) * 100)) if verified else 0

        text_widget = self._create_scrollable_text(parent, height=16, width=56)
        text_widget.insert(tk.END, "Community Security Advanced Metrics\n")
        text_widget.insert(tk.END, "=" * 48 + "\n\n")
        text_widget.insert(tk.END, f"Pending Verification Queue: {len(pending)}\n")
        text_widget.insert(tk.END, f"Verified Incidents: {len(verified)}\n")
        text_widget.insert(tk.END, f"Escalated to Government: {len(escalated)}\n")
        text_widget.insert(tk.END, f"Escalation Conversion: {conversion}%\n\n")
        text_widget.insert(tk.END, "Operational Guidance:\n")
        text_widget.insert(tk.END, "- Prioritize critical + high incidents first\n")
        text_widget.insert(tk.END, "- Escalate verified high-risk incidents quickly\n")
        text_widget.insert(tk.END, "- Use Priority Queue to balance responder load\n")
        text_widget.config(state=tk.DISABLED)

    def _create_government_advanced_panel(self, parent):
        all_reports = self.alert_service.get_all_alerts(limit=500)
        critical = [a for a in all_reports if (a.severity or '').lower() == 'critical']
        high = [a for a in all_reports if (a.severity or '').lower() == 'high']
        unresolved = [a for a in all_reports if (a.status or '').lower() not in {'resolved', 'rejected', 'false_alarm'}]

        text_widget = self._create_scrollable_text(parent, height=16, width=56)
        text_widget.insert(tk.END, "Government Deployment Readiness\n")
        text_widget.insert(tk.END, "=" * 48 + "\n\n")
        text_widget.insert(tk.END, f"All Reported Issues: {len(all_reports)}\n")
        text_widget.insert(tk.END, f"Critical Reports: {len(critical)}\n")
        text_widget.insert(tk.END, f"High Severity Reports: {len(high)}\n")
        text_widget.insert(tk.END, f"Open Government Actions: {len(unresolved)}\n\n")
        text_widget.insert(tk.END, "Strategic Guidance:\n")
        text_widget.insert(tk.END, "- Resolve oldest critical escalations first\n")
        text_widget.insert(tk.END, "- Generate official reports for command briefings\n")
        text_widget.insert(tk.END, "- Use deployment tools to document field response\n")
        text_widget.config(state=tk.DISABLED)

    def _show_verification_queue(self, user):
        """Show community security verification workflow window"""
        pending_alerts = self.alert_service.get_alerts_for_verification()
        
        if not pending_alerts:
            messagebox.showinfo("Verification Queue", "✅ No pending reports to verify. All caught up!")
            return
        
        window = tk.Toplevel()
        window.title(f"🛡️ Community Security - Verification Queue ({len(pending_alerts)} pending)")
        window.geometry("1040x720")

        role_theme = self.ROLE_THEME.get(user.role, self.ROLE_THEME['community_security'])
        
        # Header
        header = tk.Frame(window, bg=role_theme['accent'], height=50)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        tk.Label(
            header,
            text=f"📋 Pending Reports: {len(pending_alerts)} | Your Role: Community Security Officer",
            font=("Segoe UI", 12, "bold"),
            bg=role_theme['accent'],
            fg="#ffffff",
            padx=15,
            pady=12
        ).pack(side=tk.LEFT)
        
        # Main frame
        main = ttk.Frame(window)
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left panel: Alert list
        list_frame = ttk.LabelFrame(main, text="Pending Reports", padding="10")
        list_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # Create Treeview for alerts
        columns = ("ID", "Type", "Severity", "Location", "Time", "Status")
        tree = ttk.Treeview(list_frame, columns=columns, height=18, show='headings')
        
        tree.column("ID", width=40)
        tree.column("Type", width=120)
        tree.column("Severity", width=80)
        tree.column("Location", width=200)
        tree.column("Time", width=150)
        tree.column("Status", width=100)
        
        tree.heading("ID", text="ID")
        tree.heading("Type", text="Incident Type")
        tree.heading("Severity", text="Severity")
        tree.heading("Location", text="Location")
        tree.heading("Time", text="Reported")
        tree.heading("Status", text="Status")
        
        def refresh_queue(select_alert_id: int | None = None):
            latest = self.alert_service.get_alerts_for_verification()
            for item in tree.get_children():
                tree.delete(item)

            for alert in latest:
                severity_icon = "🔴" if alert.severity == "critical" else "🟠" if alert.severity == "high" else "🟡"
                row_id = tree.insert('', tk.END, values=(
                    alert.id,
                    alert.incident_type,
                    f"{severity_icon} {alert.severity.upper()}",
                    alert.location,
                    alert.timestamp[:16] if alert.timestamp else "N/A",
                    (alert.verification_status or "pending").upper()
                ))
                if select_alert_id is not None and int(alert.id) == int(select_alert_id):
                    tree.selection_set(row_id)
                    tree.focus(row_id)
                    tree.see(row_id)
        
        scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Right panel: Detail view
        detail_frame = ttk.LabelFrame(main, text="Alert Details & Verification", padding="10")
        detail_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        detail_text = tk.Text(detail_frame, height=35, width=45, wrap=tk.WORD)
        detail_scroll = ttk.Scrollbar(detail_frame, orient=tk.VERTICAL, command=detail_text.yview)
        detail_text.configure(yscrollcommand=detail_scroll.set)
        
        detail_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        detail_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Selection handler
        def on_select(evt):
            selection = tree.selection()
            detail_text.config(state=tk.NORMAL)
            detail_text.delete(1.0, tk.END)
            
            if selection:
                alert_id = int(tree.item(selection[0])['values'][0])
                alert = self.alert_service.get_alert_by_id(alert_id)
                
                if alert:
                    detail_text.insert(tk.END, f"INCIDENT REPORT #{alert.id}\n")
                    detail_text.insert(tk.END, "=" * 43 + "\n\n")
                    detail_text.insert(tk.END, f"Type: {alert.incident_type}\n")
                    detail_text.insert(tk.END, f"Location: {alert.location}\n")
                    detail_text.insert(tk.END, f"Severity: {alert.severity.upper()}\n")
                    detail_text.insert(tk.END, f"Reported: {alert.timestamp}\n\n")
                    detail_text.insert(tk.END, f"Description:\n{alert.description}\n\n")
                    if alert.photo_path:
                        detail_text.insert(tk.END, f"📸 Photo: {alert.photo_path}\n\n")
                    detail_text.insert(tk.END, "-" * 43 + "\n")
                    detail_text.insert(tk.END, f"Reported by: User #{alert.user_id}\n\n")
                    detail_text.insert(tk.END, "📋 ACTION REQUIRED:\n")
                    detail_text.insert(tk.END, "Review the incident and approve or reject.\n")
            
            detail_text.config(state=tk.DISABLED)
        
        tree.bind('<<TreeviewSelect>>', on_select)

        def _scroll_tree(event):
            delta = -1 if event.delta > 0 else 1
            tree.yview_scroll(delta, 'units')
            return 'break'

        def _scroll_details(event):
            delta = -1 if event.delta > 0 else 1
            detail_text.yview_scroll(delta, 'units')
            return 'break'

        tree.bind('<MouseWheel>', _scroll_tree)
        detail_text.bind('<MouseWheel>', _scroll_details)

        context_menu = tk.Menu(tree, tearoff=0)
        
        # Action buttons
        button_frame = ttk.Frame(window)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        def approve_alert():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Action Required", "Please select an alert to verify")
                return
            
            alert_id = int(tree.item(selection[0])['values'][0])
            
            # Verification note window
            verify_win = tk.Toplevel(window)
            verify_win.title("Verify Alert")
            verify_win.geometry("500x250")
            
            tk.Label(verify_win, text="✅ APPROVE THIS INCIDENT REPORT", font=("Segoe UI", 11, "bold"), fg="#059669").pack(pady=10)
            
            tk.Label(verify_win, text="Optional verification note:", font=("Segoe UI", 9)).pack(anchor=tk.W, padx=15)
            note_text = tk.Text(verify_win, height=6, width=60)
            note_text.pack(padx=15, pady=5, fill=tk.BOTH, expand=True)
            note_text.insert(tk.END, "Photo evidence verified. Incident appears legitimate.")
            
            def do_verify():
            
                note = note_text.get(1.0, tk.END).strip()
                success, msg = self.alert_service.verify_alert(alert_id, user.id, True, note)
                if success:
                    alert = self.alert_service.get_alert_by_id(alert_id)
                    # Trigger alarm for critical and high severity incidents
                    if self.alarm_engine and alert and alert.severity in ('critical', 'high'):
                        alarm_success, alarm_msg = self.alarm_engine.start_global_alarm(
                            alert_id=alert_id,
                            reason=f"Alert #{alert_id}: {alert.incident_type} at {alert.location}",
                            requested_by=user.id,
                            severity=alert.severity,
                            source='verification'
                        )
                        alarm_status = f"\n\n🔊 {alarm_msg}" if alarm_success else f"\n\n⚠️ Alarm trigger: {alarm_msg}"
                    else:
                        alarm_status = "\n\n📢 Medium severity - Notification sent (no alarm)"
                    
                    messagebox.showinfo("Verified", f"✅ Alert #{alert_id} APPROVED!{alarm_status}\n\n{msg}")
                    self._notify_security_dashboards_update(alert_id, 'approved', user.name)
                    verify_win.destroy()
                    refresh_queue(select_alert_id=alert_id)
                else:
                    messagebox.showerror("Error", msg)
            tk.Button(
                verify_win,
                text="✅ APPROVE & TRIGGER ALARM",
                command=do_verify,
                bg=self.ACTION_COLORS['success'],
                fg="white",
                activebackground=self.ACTION_COLORS['success_active'],
                font=("Segoe UI", 10, "bold"),
                padx=20,
                pady=10
            ).pack(pady=15)
        
        def reject_alert():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Action Required", "Please select an alert to reject")
                return
            
            alert_id = int(tree.item(selection[0])['values'][0])
            
            reject_win = tk.Toplevel(window)
            reject_win.title("Reject Alert")
            reject_win.geometry("500x250")
            
            tk.Label(reject_win, text="❌ REJECT THIS REPORT AS FALSE ALARM", font=("Segoe UI", 11, "bold"), fg="#dc2626").pack(pady=10)
            
            tk.Label(reject_win, text="Reason for rejection:", font=("Segoe UI", 9)).pack(anchor=tk.W, padx=15)
            reason_text = tk.Text(reject_win, height=6, width=60)
            reason_text.pack(padx=15, pady=5, fill=tk.BOTH, expand=True)
            reason_text.insert(tk.END, "Insufficient evidence. Location could not be verified.")
            
            def do_reject():
                reason = reason_text.get(1.0, tk.END).strip()
                success, msg = self.alert_service.verify_alert(alert_id, user.id, False, reason)
                if success:
                    messagebox.showinfo("Rejected", f"❌ Alert #{alert_id} MARKED AS FALSE ALARM\n\n{msg}")
                    self._notify_security_dashboards_update(alert_id, 'disapproved', user.name)
                    reject_win.destroy()
                    refresh_queue(select_alert_id=alert_id)
                else:
                    messagebox.showerror("Error", msg)
            
            tk.Button(
                reject_win,
                text="❌ REJECT & MARK FALSE ALARM",
                command=do_reject,
                bg=self.ACTION_COLORS['danger'],
                fg="white",
                activebackground=self.ACTION_COLORS['danger_active'],
                font=("Segoe UI", 10, "bold"),
                padx=20,
                pady=10
            ).pack(pady=15)

        def delete_alert():
            try:
                selection = tree.selection()
                if not selection:
                    messagebox.showwarning("Action Required", "Please select an alert to delete")
                    return

                alert_id = int(tree.item(selection[0])['values'][0])
                confirm = messagebox.askyesno(
                    "Delete Alert",
                    f"Delete alert #{alert_id} permanently? This cannot be undone.",
                )
                if not confirm:
                    return

                success, msg = self.alert_service.delete_alert(alert_id)
                if success:
                    messagebox.showinfo("Delete Alert", msg)
                    self._notify_security_dashboards_update(alert_id, 'deleted', user.name)
                    refresh_queue()
                else:
                    messagebox.showerror("Delete Alert", f"Deletion failed: {msg}")
            except Exception as e:
                messagebox.showerror("Delete Alert Error", f"An error occurred while deleting the alert: {str(e)}")

        def remove_alert():
            delete_alert()

        def view_selected_report():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Action Required", "Please select a report")
                return
            on_select(None)

        def on_tree_right_click(event):
            row_id = tree.identify_row(event.y)
            if not row_id:
                return
            tree.selection_set(row_id)
            tree.focus(row_id)
            try:
                context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                context_menu.grab_release()

        context_menu.add_command(label='Approve Report', command=approve_alert)
        context_menu.add_command(label='Disapprove Report', command=reject_alert)
        context_menu.add_command(label='Delete Report', command=delete_alert)
        context_menu.add_command(label='Remove Report', command=remove_alert)
        context_menu.add_separator()
        context_menu.add_command(label='View Report Details', command=view_selected_report)
        tree.bind('<Button-3>', on_tree_right_click)

        ttk.Label(
            button_frame,
            text='Tip: Right-click any report for quick admin controls.',
            style='Subtle.TLabel'
        ).pack(side=tk.RIGHT, padx=6)
        
        ttk.Button(button_frame, text="✅ Approve & Trigger Alarm", command=approve_alert).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="❌ Disapprove", command=reject_alert).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🗑 Delete", command=delete_alert).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🧹 Remove", command=remove_alert).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🔄 Refresh", command=refresh_queue).pack(side=tk.LEFT, padx=5)

        refresh_queue()

    def _show_government_queue(self, user):
        """Show government security incident queue window"""
        escalated_alerts = self.alert_service.get_all_alerts(limit=600)
        
        if not escalated_alerts:
            messagebox.showinfo("Government Queue", "✅ No reported incidents in queue.")
            return
        
        window = tk.Toplevel()
        window.title(f"🏛️ Government Security - Incident Queue ({len(escalated_alerts)} reported)")
        window.geometry("1120x760")

        role_theme = self.ROLE_THEME.get(user.role, self.ROLE_THEME['government_security'])
        
        # Header
        header = tk.Frame(window, bg=role_theme['accent'], height=50)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        
        tk.Label(
            header,
            text=f"🚨 Government Response Queue: {len(escalated_alerts)} | Your Role: Government Security",
            font=("Segoe UI", 12, "bold"),
            bg=role_theme['accent'],
            fg="#ffffff",
            padx=15,
            pady=12
        ).pack(side=tk.LEFT)
        
        # Main frame
        main = ttk.Frame(window)
        main.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Left panel: Incident list
        list_frame = ttk.LabelFrame(main, text="All Reported Incidents", padding="10")
        list_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        # Create Treeview
        columns = ("ID", "Type", "Location", "Reported", "Verified", "Severity", "Status")
        tree = ttk.Treeview(list_frame, columns=columns, height=20, show='headings')
        
        tree.column("ID", width=40)
        tree.column("Type", width=110)
        tree.column("Location", width=180)
        tree.column("Reported", width=130)
        tree.column("Verified", width=130)
        tree.column("Severity", width=80)
        tree.column("Status", width=100)
        
        for col in columns:
            tree.heading(col, text=col)
        
        def refresh_queue(select_alert_id: int | None = None):
            latest = self.alert_service.get_all_alerts(limit=600)
            for item in tree.get_children():
                tree.delete(item)

            for alert in latest:
                severity_icon = "🔴" if alert.severity == "critical" else "🟠" if alert.severity == "high" else "🟡"
                row_id = tree.insert('', tk.END, values=(
                    alert.id,
                    alert.incident_type,
                    alert.location,
                    alert.timestamp[:10] if alert.timestamp else "N/A",
                    alert.verified_at[:10] if alert.verified_at else "N/A",
                    f"{severity_icon} {alert.severity.upper()}",
                    (alert.status or "pending").upper()
                ))
                if select_alert_id is not None and int(alert.id) == int(select_alert_id):
                    tree.selection_set(row_id)
                    tree.focus(row_id)
                    tree.see(row_id)
        
        scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Right panel: Full incident details
        detail_frame = ttk.LabelFrame(main, text="Incident Analysis & Response", padding="10")
        detail_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        detail_text = tk.Text(detail_frame, height=40, width=50, wrap=tk.WORD)
        detail_scroll = ttk.Scrollbar(detail_frame, orient=tk.VERTICAL, command=detail_text.yview)
        detail_text.configure(yscrollcommand=detail_scroll.set)
        
        detail_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        detail_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Selection handler
        def on_select(evt):
            selection = tree.selection()
            detail_text.config(state=tk.NORMAL)
            detail_text.delete(1.0, tk.END)
            
            if selection:
                alert_id = int(tree.item(selection[0])['values'][0])
                alert = self.alert_service.get_alert_by_id(alert_id)
                
                if alert:
                    detail_text.insert(tk.END, f"GOVERNMENT INCIDENT REPORT #{alert.id}\n")
                    detail_text.insert(tk.END, "=" * 48 + "\n\n")
                    detail_text.insert(tk.END, f"Incident Type: {alert.incident_type}\n")
                    detail_text.insert(tk.END, f"Location: {alert.location}\n")
                    detail_text.insert(tk.END, f"Severity: {alert.severity.upper()}\n")
                    detail_text.insert(tk.END, f"Reported: {alert.timestamp}\n")
                    detail_text.insert(tk.END, f"Verified: {alert.verified_at}\n\n")
                    
                    detail_text.insert(tk.END, f"Reported by: Citizen #{alert.user_id}\n")
                    detail_text.insert(tk.END, f"Verified by: Officer #{alert.verified_by}\n\n")
                    
                    detail_text.insert(tk.END, f"Description:\n{alert.description}\n\n")
                    detail_text.insert(tk.END, "-" * 48 + "\n")
                    detail_text.insert(tk.END, f"Verification Note:\n{alert.verification_note or 'N/A'}\n\n")
                    
                    if alert.photo_path:
                        detail_text.insert(tk.END, f"📸 Evidence: {alert.photo_path}\n\n")
                    
                    detail_text.insert(tk.END, "-" * 48 + "\n")
                    detail_text.insert(tk.END, f"Status: {alert.status}\n")
                    detail_text.insert(tk.END, f"Escalated: {alert.escalated_at or 'N/A'}\n\n")
                    detail_text.insert(tk.END, "🔧 GOVERNMENT ACTIONS:\n")
                    detail_text.insert(tk.END, "• Generate official report\n")
                    detail_text.insert(tk.END, "• Coordinate response\n")
                    detail_text.insert(tk.END, "• Deploy resources\n")
                    detail_text.insert(tk.END, "• Archive incident\n")
            
            detail_text.config(state=tk.DISABLED)
        
        tree.bind('<<TreeviewSelect>>', on_select)

        def _scroll_tree(event):
            delta = -1 if event.delta > 0 else 1
            tree.yview_scroll(delta, 'units')
            return 'break'

        def _scroll_details(event):
            delta = -1 if event.delta > 0 else 1
            detail_text.yview_scroll(delta, 'units')
            return 'break'

        tree.bind('<MouseWheel>', _scroll_tree)
        detail_text.bind('<MouseWheel>', _scroll_details)

        context_menu = tk.Menu(tree, tearoff=0)
        
        # Action buttons
        button_frame = ttk.Frame(window)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        def generate_report():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Action Required", "Please select an incident")
                return
            
            alert_id = int(tree.item(selection[0])['values'][0])
            alert = self.alert_service.get_alert_by_id(alert_id)
            
            if not alert:
                messagebox.showerror("Error", "Incident not found")
                return
            
            try:
                from services import GovernmentReportService
                report_service = GovernmentReportService()
                
                # Get names for the report
                reporter = self.user_service.get_user_by_id(alert.user_id)
                verifier = self.user_service.get_user_by_id(alert.verified_by)
                
                reporter_name = f"{reporter.name}" if reporter else f"User {alert.user_id}"
                verifier_name = f"{verifier.name}" if verifier else f"Officer {alert.verified_by}"
                
                txt_path = report_service.export_txt(alert, reporter_name, verifier_name)
                pdf_path = report_service.export_pdf(alert, reporter_name, verifier_name)
                
                msg = f"✅ Report generated!\n\n📄 TXT: {txt_path}"
                if pdf_path:
                    msg += f"\n\n📋 PDF: {pdf_path}"
                
                messagebox.showinfo("Report Generated", msg)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to generate report: {str(e)}")
        
        def mark_resolved():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Action Required", "Please select an incident")
                return
            
            alert_id = int(tree.item(selection[0])['values'][0])
            success, msg = self.alert_service.update_alert_status(alert_id, "resolved")
            
            if success:
                messagebox.showinfo("Success", f"✅ Incident #{alert_id} marked as resolved")
                self._notify_security_dashboards_update(alert_id, 'marked resolved', user.name)
                refresh_queue(select_alert_id=alert_id)
            else:
                messagebox.showerror("Error", msg)

        def approve_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Action Required", "Please select an incident")
                return

            alert_id = int(tree.item(selection[0])['values'][0])

            approve_win = tk.Toplevel(window)
            approve_win.title("Approve Incident")
            approve_win.geometry("520x260")

            tk.Label(
                approve_win,
                text="✅ APPROVE INCIDENT (GOVERNMENT SECURITY)",
                font=("Segoe UI", 11, "bold"),
                fg="#059669"
            ).pack(pady=10)

            tk.Label(approve_win, text="Verification note:", font=("Segoe UI", 9)).pack(anchor=tk.W, padx=15)
            note_text = tk.Text(approve_win, height=6, width=62)
            note_text.pack(padx=15, pady=5, fill=tk.BOTH, expand=True)
            note_text.insert(tk.END, "Reviewed by government security and approved for active response.")

            def do_approve():
                note = note_text.get(1.0, tk.END).strip()
                success, msg = self.alert_service.verify_alert(
                    alert_id,
                    user.id,
                    approved=True,
                    note=note,
                )
                if success:
                    messagebox.showinfo("Approve", msg)
                    self._notify_security_dashboards_update(alert_id, 'approved', user.name)
                    approve_win.destroy()
                    refresh_queue(select_alert_id=alert_id)
                else:
                    messagebox.showerror("Approve", msg)

            tk.Button(
                approve_win,
                text="✅ APPROVE INCIDENT",
                command=do_approve,
                bg=self.ACTION_COLORS['success'],
                fg="white",
                activebackground=self.ACTION_COLORS['success_active'],
                font=("Segoe UI", 10, "bold"),
                padx=20,
                pady=10,
            ).pack(pady=12)

        def disapprove_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Action Required", "Please select an incident")
                return

            alert_id = int(tree.item(selection[0])['values'][0])
            success, msg = self.alert_service.verify_alert(
                alert_id,
                user.id,
                approved=False,
                note='Disapproved by government security',
            )
            if success:
                messagebox.showinfo("Disapprove", msg)
                self._notify_security_dashboards_update(alert_id, 'disapproved', user.name)
                refresh_queue(select_alert_id=alert_id)
            else:
                messagebox.showerror("Disapprove", msg)

        def delete_selected():
            try:
                selection = tree.selection()
                if not selection:
                    messagebox.showwarning("Action Required", "Please select an incident")
                    return

                alert_id = int(tree.item(selection[0])['values'][0])
                confirm = messagebox.askyesno(
                    "Delete Incident",
                    f"Delete incident #{alert_id} permanently? This cannot be undone.",
                )
                if not confirm:
                    return

                success, msg = self.alert_service.delete_alert(alert_id)
                if success:
                    messagebox.showinfo("Delete Incident", msg)
                    self._notify_security_dashboards_update(alert_id, 'deleted', user.name)
                    refresh_queue()
                else:
                    messagebox.showerror("Delete Incident", f"Deletion failed: {msg}")
            except Exception as e:
                messagebox.showerror("Delete Incident Error", f"An error occurred while deleting the incident: {str(e)}")

        def remove_selected():
            delete_selected()

        def view_selected_report():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Action Required", "Please select an incident")
                return
            on_select(None)

        def on_tree_right_click(event):
            row_id = tree.identify_row(event.y)
            if not row_id:
                return
            tree.selection_set(row_id)
            tree.focus(row_id)
            try:
                context_menu.tk_popup(event.x_root, event.y_root)
            finally:
                context_menu.grab_release()

        context_menu.add_command(label='Approve Report', command=approve_selected)
        context_menu.add_command(label='Disapprove Report', command=disapprove_selected)
        context_menu.add_command(label='Delete Report', command=delete_selected)
        context_menu.add_command(label='Remove Report', command=remove_selected)
        context_menu.add_separator()
        context_menu.add_command(label='View Report Details', command=view_selected_report)
        tree.bind('<Button-3>', on_tree_right_click)

        ttk.Label(
            button_frame,
            text='Tip: Right-click any incident for quick admin controls.',
            style='Subtle.TLabel'
        ).pack(side=tk.RIGHT, padx=6)
        
        ttk.Button(button_frame, text="📊 Generate Official Report", command=generate_report).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="✅ Approve", command=approve_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="✅ Mark as Resolved", command=mark_resolved).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="❌ Disapprove", command=disapprove_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🗑 Delete", command=delete_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🧹 Remove", command=remove_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="🔄 Refresh", command=refresh_queue).pack(side=tk.LEFT, padx=5)

        refresh_queue()
