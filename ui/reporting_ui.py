"""
Incident Reporting UI Module
Citizen incident reporting workflow controls
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import random

from models import IncidentType
from services import AlertService, NotificationService
from services.geolocation_service import GeolocationService

class IncidentReportingUI:
    """Citizen incident reporting interface."""

    VISUAL_THEME = {
        'notice_bg': '#eaf3ff',
        'notice_fg': '#1e3a8a',
        'muted_fg': '#475569',
        'border': '#cbd5e1',
    }

    def __init__(self, alert_service: AlertService, notification_service: NotificationService):
        self.alert_service = alert_service
        self.notification_service = notification_service
        self.current_user = None

        self.incident_type_var = tk.StringVar(value=IncidentType.OTHER.value)
        self.report_type_var = tk.StringVar()
        self.severity_var = tk.StringVar(value='medium')
        self.location_var = tk.StringVar()
        self.street_address_var = tk.StringVar()
        self.zip_code_var = tk.StringVar()
        self.latitude_var = tk.StringVar()
        self.longitude_var = tk.StringVar()
        self.simulated_area_var = tk.StringVar()
        self.safety_tip_var = tk.StringVar(value='Safety Tip: Share clear report details so security can act quickly.')
        self._mock_areas = sorted(GeolocationService.LOCATIONS_DB.keys())

        self.description_text = None
        self.recent_tree = None

    def create_report_ui(self, parent, user) -> tk.Frame:
        """Create a scrollable incident reporting view for citizens."""
        self.current_user = user

        root_frame = ttk.Frame(parent)

        canvas = tk.Canvas(root_frame, highlightthickness=0)
        v_scroll = ttk.Scrollbar(root_frame, orient=tk.VERTICAL, command=canvas.yview)
        h_scroll = ttk.Scrollbar(root_frame, orient=tk.HORIZONTAL, command=canvas.xview)
        canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        content = ttk.Frame(canvas, padding="20")
        canvas_window = canvas.create_window((0, 0), window=content, anchor="nw")

        def _sync_scroll_region(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _fit_content_width(_event=None):
            canvas.itemconfigure(canvas_window, width=canvas.winfo_width())

        content.bind("<Configure>", _sync_scroll_region)
        canvas.bind("<Configure>", _fit_content_width)

        self._bind_mousewheel(canvas)

        # Workflow Status Indicator
        workflow_frame = tk.Frame(
            content,
            bg=self.VISUAL_THEME['notice_bg'],
            bd=1,
            relief=tk.SOLID,
            highlightthickness=1,
            highlightbackground=self.VISUAL_THEME['border']
        )
        workflow_frame.pack(fill=tk.X, pady=(0, 14))
        
        ttk.Label(
            workflow_frame,
            text="📋 Report Workflow: You Submit → Community Security Verifies → Government Security Deploys Response",
            font=("Segoe UI", 9, "bold"),
            background=self.VISUAL_THEME['notice_bg'],
            foreground=self.VISUAL_THEME['notice_fg']
        ).pack(padx=10, pady=8, anchor=tk.W)

        title = ttk.Label(content, text="🚨 Report New Incident", style='SectionTitle.TLabel')
        title.pack(pady=(0, 12), anchor=tk.W)

        subtitle = ttk.Label(
            content,
            text=(
                "Your report is crucial for community safety. Community Security verifies each report. "
                "Government Security deployment is triggered only after verification."
            ),
            wraplength=900,
            font=("Segoe UI", 9)
        )
        subtitle.pack(fill=tk.X, pady=(0, 14), anchor=tk.W)

        form = ttk.LabelFrame(content, text="Incident Details", padding="12")
        form.pack(fill=tk.X, pady=8)

        row1 = ttk.Frame(form)
        row1.pack(fill=tk.X, pady=6)

        ttk.Label(row1, text="Incident Type:", width=16, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(0, 4))
        type_combo = ttk.Combobox(
            row1,
            textvariable=self.incident_type_var,
            values=[i.value for i in IncidentType],
            state='readonly',
            width=26
        )
        type_combo.pack(side=tk.LEFT, padx=4)
        type_combo.bind('<<ComboboxSelected>>', lambda _e: self._update_safety_tip())

        ttk.Label(row1, text="Severity:", width=10, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(14, 4))
        severity_combo = ttk.Combobox(
            row1,
            textvariable=self.severity_var,
            values=['low', 'medium', 'high', 'critical'],
            state='readonly',
            width=16
        )
        severity_combo.pack(side=tk.LEFT, padx=4)

        row1b = ttk.Frame(form)
        row1b.pack(fill=tk.X, pady=6)

        ttk.Label(row1b, text="Report Type:", width=16, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Entry(
            row1b,
            textvariable=self.report_type_var,
            width=64
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)

        ttk.Label(
            row1b,
            text="(e.g. armed robbery, gas leak, missing child)",
            font=("Segoe UI", 8)
        ).pack(side=tk.LEFT, padx=(8, 0))

        row2 = ttk.Frame(form)
        row2.pack(fill=tk.X, pady=6)

        ttk.Label(row2, text="Location:", width=16, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Entry(row2, textvariable=self.location_var, width=64).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)

        row2gps = ttk.Frame(form)
        row2gps.pack(fill=tk.X, pady=6)

        ttk.Label(row2gps, text="Simulate GPS Area:", width=16, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(0, 4))
        gps_combo = ttk.Combobox(
            row2gps,
            textvariable=self.simulated_area_var,
            values=self._mock_areas,
            state='readonly',
            width=34
        )
        gps_combo.pack(side=tk.LEFT, padx=4)

        def apply_simulated_gps(_event=None):
            selected = (self.simulated_area_var.get() or '').strip()
            if not selected:
                return
            coords = GeolocationService.LOCATIONS_DB.get(selected)
            if not coords:
                return
            self.location_var.set(selected)
            self.latitude_var.set(f"{float(coords.get('lat', 0.0)):.6f}")
            self.longitude_var.set(f"{float(coords.get('lon', 0.0)):.6f}")

        gps_combo.bind('<<ComboboxSelected>>', apply_simulated_gps)
        ttk.Button(
            row2gps,
            text='Apply GPS',
            command=apply_simulated_gps,
            style='Secondary.TButton'
        ).pack(side=tk.LEFT, padx=(8, 0))
        
        def apply_random_simulated_gps():
            if not self._mock_areas:
                return
            selected = random.choice(self._mock_areas)
            self.simulated_area_var.set(selected)
            apply_simulated_gps()

        ttk.Button(
            row2gps,
            text='🎲 GPS Random Simulate',
            command=apply_random_simulated_gps,
            style='Secondary.TButton'
        ).pack(side=tk.LEFT, padx=(8, 0))

        ttk.Label(
            row2gps,
            text='(Auto-fills Location + Latitude/Longitude)',
            style='Subtle.TLabel'
        ).pack(side=tk.LEFT, padx=(8, 0))

        row2b = ttk.Frame(form)
        row2b.pack(fill=tk.X, pady=6)

        ttk.Label(row2b, text="Street Address:", width=16, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Entry(row2b, textvariable=self.street_address_var, width=50).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=4)

        ttk.Label(row2b, text="Zip Code:", width=10, font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=(12, 4))
        ttk.Entry(row2b, textvariable=self.zip_code_var, width=18).pack(side=tk.LEFT, padx=4)

        row3 = ttk.Frame(form)
        row3.pack(fill=tk.X, pady=6)

        ttk.Label(row3, text="Latitude (optional):", width=16, font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Entry(row3, textvariable=self.latitude_var, width=20).pack(side=tk.LEFT, padx=4)

        ttk.Label(row3, text="Longitude (optional):", width=16, font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(14, 4))
        ttk.Entry(row3, textvariable=self.longitude_var, width=20).pack(side=tk.LEFT, padx=4)

        row4 = ttk.Frame(form)
        row4.pack(fill=tk.BOTH, expand=True, pady=6)

        ttk.Label(row4, text="Description:", width=16, font=("Segoe UI", 9, "bold")).pack(side=tk.TOP, anchor=tk.W)

        desc_frame = ttk.Frame(row4)
        desc_frame.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        desc_scroll = ttk.Scrollbar(desc_frame)
        desc_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.description_text = tk.Text(desc_frame, height=8, wrap=tk.WORD, yscrollcommand=desc_scroll.set)
        self.description_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        desc_scroll.config(command=self.description_text.yview)

        self._bind_text_wheel(self.description_text)

        tip_row = ttk.Frame(form)
        tip_row.pack(fill=tk.X, pady=(6, 2))
        ttk.Label(
            tip_row,
            textvariable=self.safety_tip_var,
            style='Subtle.TLabel'
        ).pack(anchor=tk.W)

        controls = ttk.Frame(content)
        controls.pack(fill=tk.X, pady=10)

        ttk.Button(controls, text="Submit Report", command=self._submit_report, style='Primary.TButton').pack(side=tk.LEFT, padx=4)
        ttk.Button(controls, text="Reset Form", command=self._reset_form).pack(side=tk.LEFT, padx=4)

        self.status_label = ttk.Label(controls, text="")
        self.status_label.pack(side=tk.RIGHT)

        return root_frame

    def _bind_mousewheel(self, canvas: tk.Canvas):
        def _on_wheel(event):
            delta = -1 if event.delta > 0 else 1
            canvas.yview_scroll(delta, 'units')
            return 'break'

        def _on_shift_wheel(event):
            delta = -1 if event.delta > 0 else 1
            canvas.xview_scroll(delta, 'units')
            return 'break'

        def _bind_handlers(_event):
            canvas.bind_all('<MouseWheel>', _on_wheel)
            canvas.bind_all('<Shift-MouseWheel>', _on_shift_wheel)

        def _unbind_handlers(_event):
            canvas.unbind_all('<MouseWheel>')
            canvas.unbind_all('<Shift-MouseWheel>')

        canvas.bind('<Enter>', _bind_handlers)
        canvas.bind('<Leave>', _unbind_handlers)

    @staticmethod
    def _bind_text_wheel(text_widget: tk.Text):
        def _on_wheel(event):
            delta = -1 if event.delta > 0 else 1
            text_widget.yview_scroll(delta, 'units')
            return 'break'

        text_widget.bind('<MouseWheel>', _on_wheel)

    @staticmethod
    def _bind_tree_wheel(tree: ttk.Treeview):
        def _on_wheel(event):
            delta = -1 if event.delta > 0 else 1
            tree.yview_scroll(delta, 'units')
            return 'break'

        def _on_shift_wheel(event):
            delta = -1 if event.delta > 0 else 1
            tree.xview_scroll(delta, 'units')
            return 'break'

        tree.bind('<MouseWheel>', _on_wheel)
        tree.bind('<Shift-MouseWheel>', _on_shift_wheel)

    def _parse_optional_float(self, text_value: str):
        raw = (text_value or '').strip()
        if not raw:
            return None
        return float(raw)

    def _submit_report(self):
        if not self.current_user:
            messagebox.showerror('Report Incident', 'No active user session found. Please switch profile and try again.')
            return

        description = self.description_text.get('1.0', tk.END).strip()
        custom_report_type = self.report_type_var.get().strip()

        incident_type = self.incident_type_var.get().strip()
        if custom_report_type:
            incident_type = f"{incident_type} | {custom_report_type}"

        try:
            latitude = self._parse_optional_float(self.latitude_var.get())
            longitude = self._parse_optional_float(self.longitude_var.get())
        except ValueError:
            messagebox.showerror('Validation', 'Latitude/Longitude must be valid numbers.')
            return

        success, msg, alert_id = self.alert_service.report_incident(
            user_id=self.current_user.id,
            incident_type=incident_type,
            description=description,
            location=self.location_var.get().strip(),
            street_address=self.street_address_var.get().strip(),
            zip_code=self.zip_code_var.get().strip(),
            latitude=latitude,
            longitude=longitude,
            severity=self.severity_var.get(),
            photo_path=None,
        )

        if not success or not alert_id:
            messagebox.showerror('Report Incident', msg)
            self.status_label.config(text='Submission failed')
            return

        comm_count, comm_msg = self.notification_service.send_notification_to_role(
            alert_id,
            'community_security',
            (
                f"New incident report pending verification: "
                f"{incident_type} at {self.location_var.get().strip()} "
                f"(severity: {self.severity_var.get().upper()})"
            )
        )

        gov_count, gov_msg = self.notification_service.send_notification_to_role(
            alert_id,
            'government_security',
            (
                f"New citizen incident report received: "
                f"{incident_type} at {self.location_var.get().strip()} "
                f"(severity: {self.severity_var.get().upper()})"
            )
        )

        notify_warnings = []
        if comm_count == 0:
            notify_warnings.append(f'Community Security notification warning: {comm_msg}')
        if gov_count == 0:
            notify_warnings.append(f'Government Security notification warning: {gov_msg}')

        self.status_label.config(text=f"Submitted #{alert_id} at {datetime.now().strftime('%H:%M:%S')}")
        message = (
            f"{msg}\n\nReport ID: {alert_id}\n"
            "This report has been sent to Community Security and Government Security dashboards."
        )
        if notify_warnings:
            message += "\n\nWarnings:\n- " + "\n- ".join(notify_warnings)
            messagebox.showwarning('Report Submitted with Warnings', message)
        else:
            messagebox.showinfo('Report Incident', message)

        self._reset_form()

    def _reset_form(self):
        self.incident_type_var.set(IncidentType.OTHER.value)
        self.report_type_var.set('')
        self.severity_var.set('medium')
        self.location_var.set('')
        self.street_address_var.set('')
        self.zip_code_var.set('')
        self.latitude_var.set('')
        self.longitude_var.set('')
        self.simulated_area_var.set('')
        self.description_text.delete('1.0', tk.END)
        self.safety_tip_var.set('Safety Tip: Share clear report details so security can act quickly.')

    def _update_safety_tip(self):
        incident = (self.incident_type_var.get() or '').lower()
        tips = {
            'fire': 'Safety Tip: Evacuate immediately and keep away from smoke paths.',
            'robbery': 'Safety Tip: Move to a safe location and avoid direct confrontation.',
            'medical': 'Safety Tip: Share patient condition and landmark for fastest response.',
            'accident': 'Safety Tip: Keep bystanders safe and report exact traffic direction.',
            'riot': 'Safety Tip: Avoid crowd centers and use secure shelter points.',
        }
        for keyword, tip in tips.items():
            if keyword in incident:
                self.safety_tip_var.set(tip)
                return
        self.safety_tip_var.set('Safety Tip: Share clear report details so security can act quickly.')

    def _load_recent_reports(self):
        if not self.recent_tree:
            return

        for item in self.recent_tree.get_children():
            self.recent_tree.delete(item)

        alerts = [a for a in self.alert_service.get_all_alerts(limit=100) if a.user_id == self.current_user.id]

        for alert in alerts[:25]:
            self.recent_tree.insert(
                '',
                tk.END,
                values=(
                    alert.id,
                    alert.incident_type,
                    alert.location,
                    alert.severity.upper(),
                    (alert.verification_status or 'pending').upper(),
                    (alert.timestamp[:16] if alert.timestamp else 'N/A')
                )
            )
