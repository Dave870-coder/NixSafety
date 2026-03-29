"""
Alerts Viewer UI Module
Role-aware alert viewing, verification, and escalation interface
"""

import tkinter as tk
from tkinter import ttk, messagebox
import os
from datetime import datetime
from services import AlertService, UserService

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas as pdf_canvas
    HAS_REPORTLAB = True
except Exception:
    A4 = None
    pdf_canvas = None
    HAS_REPORTLAB = False


class AlertsViewerUI:
    """Alerts viewing and workflow interface"""

    AUTO_REFRESH_MS = 30000

    def __init__(self, alert_service: AlertService, user_service: UserService,
                 notification_service=None, external_device_service=None,
                 alarm_engine=None, government_report_service=None,
                 on_verified_callback=None):
        self.alert_service = alert_service
        self.user_service = user_service
        self.notification_service = notification_service
        self.external_device_service = external_device_service
        self.alarm_engine = alarm_engine
        self.government_report_service = government_report_service
        self.on_verified_callback = on_verified_callback
        self.current_user = None
        self.alerts_tree = None
        self.auto_refresh_var = None
        self.search_var = None
        self.scope_var = None
        self.context_menu = None
        self._refresh_job = None
        self._viewer_frame = None
        self._type_var = None
        self._severity_var = None
        self._location_var = None
        self._hours_var = None

    def create_viewer_ui(self, parent, user) -> tk.Frame:
        self.current_user = user
        viewer_frame = ttk.Frame(parent, padding="20")
        self._viewer_frame = viewer_frame

        role_title = {
            'citizen': 'Citizen Incident Feed',
            'community_security': 'Community Security Verification Queue',
            'government_security': 'Government Security Escalation Queue'
        }.get(user.role, 'Emergency Alert Workflow')

        title = ttk.Label(
            viewer_frame,
            text=f"📋 {role_title}",
            style='SectionTitle.TLabel'
        )
        title.pack(pady=(4, 10), anchor=tk.W)

        subtitle = ttk.Label(
            viewer_frame,
            text="Monitor, verify, and escalate alerts from one control panel.",
            style='Subtle.TLabel'
        )
        subtitle.pack(fill=tk.X, pady=(0, 8), anchor=tk.W)

        filter_frame = ttk.LabelFrame(viewer_frame, text="Filters", padding="10")
        filter_frame.pack(fill=tk.X, pady=10)

        filter_row = ttk.Frame(filter_frame)
        filter_row.pack(fill=tk.X)

        ttk.Label(filter_row, text="Type:").pack(side=tk.LEFT, padx=5)
        type_var = tk.StringVar(value="All")
        self._type_var = type_var
        all_alerts = self.alert_service.get_all_alerts()
        incident_types = sorted(set(a.incident_type for a in all_alerts))
        incident_types.insert(0, "All")
        type_combo = ttk.Combobox(filter_row, textvariable=type_var,
                                 values=incident_types, state='readonly', width=15)
        type_combo.pack(side=tk.LEFT, padx=5)

        ttk.Label(filter_row, text="Severity:").pack(side=tk.LEFT, padx=5)
        severity_var = tk.StringVar(value="All")
        self._severity_var = severity_var
        severity_combo = ttk.Combobox(filter_row, textvariable=severity_var,
                                     values=['All', 'low', 'medium', 'high', 'critical'],
                                     state='readonly', width=15)
        severity_combo.pack(side=tk.LEFT, padx=5)

        ttk.Label(filter_row, text="Location:").pack(side=tk.LEFT, padx=5)
        location_var = tk.StringVar()
        self._location_var = location_var
        location_entry = ttk.Entry(filter_row, textvariable=location_var, width=20)
        location_entry.pack(side=tk.LEFT, padx=5)

        ttk.Label(filter_row, text="Hours:").pack(side=tk.LEFT, padx=5)
        hours_var = tk.StringVar(value="24")
        self._hours_var = hours_var
        hours_combo = ttk.Combobox(filter_row, textvariable=hours_var,
                                  values=["1", "6", "12", "24", "48", "All"],
                                  state='readonly', width=10)
        hours_combo.pack(side=tk.LEFT, padx=5)

        if user.role in {'community_security', 'government_security'}:
            ttk.Label(filter_row, text="Queue Scope:").pack(side=tk.LEFT, padx=5)
            self.scope_var = tk.StringVar(value='Role Queue')
            scope_combo = ttk.Combobox(
                filter_row,
                textvariable=self.scope_var,
                values=[
                    'Role Queue',
                    'All Reports',
                    'Pending Verification',
                    'Verified Reports',
                    'Escalated Reports',
                    'Resolved Reports',
                ],
                state='readonly',
                width=18
            )
            scope_combo.pack(side=tk.LEFT, padx=5)

        button_row = ttk.Frame(filter_frame)
        button_row.pack(fill=tk.X, pady=5)

        ttk.Label(button_row, text="Quick Search:").pack(side=tk.LEFT, padx=5)
        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(button_row, textvariable=self.search_var, width=24)
        search_entry.pack(side=tk.LEFT, padx=5)

        search_btn = ttk.Button(button_row, text="Find", command=lambda: self._quick_search())
        search_btn.pack(side=tk.LEFT, padx=5)

        apply_btn = ttk.Button(
            button_row,
            text="🔍 Apply",
            command=lambda: self._load_alerts(
                type_var.get(),
                severity_var.get(),
                location_var.get(),
                hours_var.get(),
                self.scope_var.get() if self.scope_var else 'Role Queue'
            )
        )
        apply_btn.pack(side=tk.LEFT, padx=5)

        reset_btn = ttk.Button(
            button_row,
            text="Reset",
            command=lambda: self._reset_filters(type_var, severity_var, location_var, hours_var, type_combo, self.scope_var)
        )
        reset_btn.pack(side=tk.LEFT, padx=5)

        self.auto_refresh_var = tk.BooleanVar(value=False)
        auto_refresh = ttk.Checkbutton(
            button_row,
            text="Auto-refresh (30s)",
            variable=self.auto_refresh_var,
            command=self._toggle_auto_refresh
        )
        auto_refresh.pack(side=tk.RIGHT, padx=5)

        tree_frame = ttk.LabelFrame(viewer_frame, text="Reported Alerts", padding="10")
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)

        self.alerts_tree = ttk.Treeview(
            tree_frame,
            columns=('ID', 'Type', 'Location', 'Severity', 'Time', 'Status', 'Verification', 'Escalated'),
            height=15,
            yscrollcommand=scrollbar.set,
            xscrollcommand=h_scrollbar.set
        )

        self.alerts_tree.column('#0', width=0, stretch=tk.NO)
        self.alerts_tree.column('ID', anchor=tk.W, width=40)
        self.alerts_tree.column('Type', anchor=tk.W, width=120)
        self.alerts_tree.column('Location', anchor=tk.W, width=150)
        self.alerts_tree.column('Severity', anchor=tk.CENTER, width=80)
        self.alerts_tree.column('Time', anchor=tk.W, width=120)
        self.alerts_tree.column('Status', anchor=tk.CENTER, width=100)
        self.alerts_tree.column('Verification', anchor=tk.CENTER, width=110)
        self.alerts_tree.column('Escalated', anchor=tk.CENTER, width=90)

        self.alerts_tree.heading('#0', text='', anchor=tk.W)
        self.alerts_tree.heading('ID', text='ID', anchor=tk.W)
        self.alerts_tree.heading('Type', text='Incident Type', anchor=tk.W)
        self.alerts_tree.heading('Location', text='Location', anchor=tk.W)
        self.alerts_tree.heading('Severity', text='Severity', anchor=tk.CENTER)
        self.alerts_tree.heading('Time', text='Time', anchor=tk.W)
        self.alerts_tree.heading('Status', text='Status', anchor=tk.CENTER)
        self.alerts_tree.heading('Verification', text='Verification', anchor=tk.CENTER)
        self.alerts_tree.heading('Escalated', text='Gov Esc.', anchor=tk.CENTER)

        self.alerts_tree.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.alerts_tree.yview)
        h_scrollbar.config(command=self.alerts_tree.xview)
        self._bind_tree_scrolling(self.alerts_tree)

        action_row = ttk.LabelFrame(viewer_frame, text="Actions", padding="8", style='Card.TLabelframe')
        action_row.pack(fill=tk.X, pady=5)

        self.verify_btn = ttk.Button(action_row, text="Verify Selected", command=self._verify_selected)
        self.verify_btn.grid(row=0, column=0, padx=5, pady=4, sticky='ew')

        self.reject_btn = ttk.Button(action_row, text="Disapprove Selected", command=self._reject_selected)
        self.reject_btn.grid(row=0, column=1, padx=5, pady=4, sticky='ew')

        self.escalate_btn = ttk.Button(action_row, text="Escalate to Government", command=self._escalate_selected)
        self.escalate_btn.grid(row=0, column=2, padx=5, pady=4, sticky='ew')
        self.deploy_btn = ttk.Button(action_row, text="Deploy Police/Security", command=self._deploy_selected)
        self.deploy_btn.grid(row=0, column=3, padx=5, pady=4, sticky='ew')

        self.reporters_btn = ttk.Button(action_row, text="Citizen Reporter Console", command=self._open_reporter_console)
        self.reporters_btn.grid(row=0, column=4, padx=5, pady=4, sticky='ew')

        self.export_btn = ttk.Button(action_row, text="Export Selected", command=self._export_selected)
        self.export_btn.grid(row=0, column=5, padx=5, pady=4, sticky='ew')

        self.print_btn = ttk.Button(action_row, text="Print Summary", command=self._print_selected)
        self.print_btn.grid(row=0, column=6, padx=5, pady=4, sticky='ew')

        self.pdf_btn = ttk.Button(action_row, text="Export PDF", command=self._export_selected_pdf)
        self.pdf_btn.grid(row=0, column=7, padx=5, pady=4, sticky='ew')

        self.delete_btn = ttk.Button(action_row, text="Delete Selected", command=self._delete_selected)
        self.delete_btn.grid(row=0, column=8, padx=5, pady=4, sticky='ew')

        for idx in range(9):
            action_row.columnconfigure(idx, weight=1)

        self._apply_role_actions()

        self.alerts_tree.bind('<Double-1>', lambda e: self._show_alert_details())
        self.alerts_tree.bind('<Button-3>', self._on_tree_right_click)

        self.context_menu = tk.Menu(self.alerts_tree, tearoff=0)
        self.context_menu.add_command(label='Approve Report', command=self._verify_selected)
        self.context_menu.add_command(label='Disapprove Report', command=self._reject_selected)
        self.context_menu.add_separator()
        self.context_menu.add_command(label='Edit / Modify Report', command=self._edit_selected)
        self.context_menu.add_command(label='Delete Report', command=self._delete_selected)
        self.context_menu.add_command(label='Remove Report', command=self._delete_selected)
        self.context_menu.add_separator()
        self.context_menu.add_command(label='View Details', command=self._show_alert_details)

        info_frame = ttk.Frame(viewer_frame)
        info_frame.pack(fill=tk.X, pady=10)
        self.info_label = ttk.Label(info_frame, text="Double-click an alert to view details")
        self.info_label.pack()

        self._load_alerts("All", "All", "", "24", self.scope_var.get() if self.scope_var else 'Role Queue')
        viewer_frame.bind('<Destroy>', lambda _e: self._cancel_refresh())
        self._schedule_refresh()
        return viewer_frame

    def _cancel_refresh(self):
        if self._refresh_job and self.alerts_tree:
            try:
                self.alerts_tree.after_cancel(self._refresh_job)
            except Exception:
                pass
        self._refresh_job = None

    def _toggle_auto_refresh(self):
        if self.auto_refresh_var and self.auto_refresh_var.get():
            self._schedule_refresh()
        else:
            self._cancel_refresh()

    def _current_scope_value(self) -> str:
        return self.scope_var.get() if self.scope_var else 'Role Queue'

    def _schedule_refresh(self):
        self._cancel_refresh()

        if not self.alerts_tree:
            return
        try:
            if not self.alerts_tree.winfo_exists():
                return
        except Exception:
            return

        if not (self.auto_refresh_var and self.auto_refresh_var.get()):
            return

        try:
            self._load_alerts(
                self._type_var.get() if self._type_var else "All",
                self._severity_var.get() if self._severity_var else "All",
                self._location_var.get() if self._location_var else "",
                self._hours_var.get() if self._hours_var else "24",
                self._current_scope_value(),
            )
        except Exception:
            pass

        try:
            self._refresh_job = self.alerts_tree.after(self.AUTO_REFRESH_MS, self._schedule_refresh)
        except Exception:
            self._refresh_job = None

    def _quick_search(self):
        keyword = (self.search_var.get() if self.search_var else '').strip().lower()
        if not keyword:
            return
        for item in self.alerts_tree.get_children():
            values = self.alerts_tree.item(item, 'values')
            hay = " ".join(str(v).lower() for v in values)
            if keyword in hay:
                self.alerts_tree.selection_set(item)
                self.alerts_tree.focus(item)
                self.alerts_tree.see(item)
                return
        messagebox.showinfo("Search", "No alert matched your search text.")

    def _role_scoped_alerts(self, hours_filter: str, scope_filter: str = 'Role Queue'):
        scope = (scope_filter or 'Role Queue').strip()
        role = self.current_user.role

        if role in {'community_security', 'government_security'}:
            if scope == 'Role Queue':
                if role == 'community_security':
                    return self.alert_service.get_alerts_for_verification()
                return self.alert_service.get_all_alerts()

            if scope == 'Escalated Reports':
                return self.alert_service.get_escalated_alerts()

            if scope == 'All Reports':
                base = self.alert_service.get_all_alerts() if hours_filter == 'All' else self.alert_service.get_recent_alerts(int(hours_filter))
                return base

            base = self.alert_service.get_all_alerts() if hours_filter == 'All' else self.alert_service.get_recent_alerts(int(hours_filter))
            if scope == 'Pending Verification':
                return [a for a in base if (a.verification_status or 'pending').lower() == 'pending' or (a.status or '').lower() == 'pending']
            if scope == 'Verified Reports':
                return [a for a in base if (a.verification_status or '').lower() == 'verified']
            if scope == 'Resolved Reports':
                return [a for a in base if (a.status or '').lower() == 'resolved']

            return base

        if hours_filter == 'All':
            return self.alert_service.get_all_alerts()
        return self.alert_service.get_recent_alerts(int(hours_filter))

    def _load_alerts(self, type_filter="All", severity_filter="All", location_filter="", hours_filter="24", scope_filter='Role Queue'):
        for item in self.alerts_tree.get_children():
            self.alerts_tree.delete(item)

        alerts = self._role_scoped_alerts(hours_filter, scope_filter)

        if type_filter != "All":
            alerts = [a for a in alerts if a.incident_type == type_filter]
        if severity_filter != "All":
            alerts = [a for a in alerts if a.severity == severity_filter]
        if location_filter.strip():
            alerts = [a for a in alerts if location_filter.lower() in a.location.lower()]

        for alert in alerts:
            timestamp = alert.timestamp[:16] if alert.timestamp else "N/A"
            tag = f"severity_{alert.severity}"
            self.alerts_tree.insert(
                '',
                tk.END,
                values=(
                    alert.id,
                    alert.incident_type,
                    alert.location,
                    alert.severity.upper(),
                    timestamp,
                    alert.status.upper(),
                    (alert.verification_status or 'pending').upper(),
                    ("YES" if alert.escalated_to_government else "NO")
                ),
                tags=(tag,)
            )

        self.alerts_tree.tag_configure('severity_low', background='#ecfdf5', foreground='#14532d')
        self.alerts_tree.tag_configure('severity_medium', background='#fffbeb', foreground='#78350f')
        self.alerts_tree.tag_configure('severity_high', background='#fff1f2', foreground='#9f1239')
        self.alerts_tree.tag_configure('severity_critical', background='#7f1d1d', foreground='#ffffff')

        pending_count = sum(1 for a in alerts if (a.verification_status or 'pending').lower() == 'pending')
        verified_count = sum(1 for a in alerts if (a.verification_status or '').lower() == 'verified')
        escalated_count = sum(1 for a in alerts if bool(a.escalated_to_government))
        self.info_label.config(
            text=(
                f"Total: {len(alerts)} | Pending: {pending_count} | "
                f"Verified: {verified_count} | Escalated: {escalated_count}"
            )
        )

    def _apply_role_actions(self):
        role = self.current_user.role
        if role == 'community_security':
            self.verify_btn.config(state=tk.NORMAL)
            self.reject_btn.config(state=tk.NORMAL)
            self.escalate_btn.config(state=tk.NORMAL)
            self.deploy_btn.config(state=tk.NORMAL)
            self.reporters_btn.config(state=tk.NORMAL)
            self.print_btn.config(state=tk.DISABLED)
            self.pdf_btn.config(state=tk.DISABLED)
            self.delete_btn.config(state=tk.NORMAL)
        elif role == 'government_security':
            self.verify_btn.config(state=tk.NORMAL)
            self.reject_btn.config(state=tk.NORMAL)
            self.escalate_btn.config(state=tk.DISABLED)
            self.deploy_btn.config(state=tk.NORMAL)
            self.reporters_btn.config(state=tk.NORMAL)
            self.print_btn.config(state=tk.NORMAL)
            self.pdf_btn.config(state=tk.NORMAL)
            self.delete_btn.config(state=tk.NORMAL)
        else:
            self.verify_btn.config(state=tk.DISABLED)
            self.reject_btn.config(state=tk.DISABLED)
            self.escalate_btn.config(state=tk.DISABLED)
            self.deploy_btn.config(state=tk.DISABLED)
            self.reporters_btn.config(state=tk.DISABLED)
            self.print_btn.config(state=tk.DISABLED)
            self.pdf_btn.config(state=tk.DISABLED)
            self.delete_btn.config(state=tk.DISABLED)

    @staticmethod
    def _bind_tree_scrolling(tree: ttk.Treeview):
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

    def _selected_alert_id(self):
        selection = self.alerts_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an alert")
            return None
        values = self.alerts_tree.item(selection[0], 'values')
        return int(values[0])

    def _is_admin_security(self) -> bool:
        return bool(self.current_user and self.current_user.role in {'community_security', 'government_security'})

    def _on_tree_right_click(self, event):
        if not self._is_admin_security() or not self.context_menu:
            return

        row_id = self.alerts_tree.identify_row(event.y)
        if not row_id:
            return

        self.alerts_tree.selection_set(row_id)
        self.alerts_tree.focus(row_id)

        try:
            self.context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.context_menu.grab_release()

    def _verify_selected(self):
        alert_id = self._selected_alert_id()
        if alert_id is None:
            return
        success, msg = self.alert_service.verify_alert(
            alert_id,
            self.current_user.id,
            approved=True,
            note=f"Verified by {self.current_user.role.replace('_', ' ')}"
        )
        if success:
            alert = self.alert_service.get_alert_by_id(alert_id)
            response_seconds = self.alert_service.get_response_time_seconds(alert_id)
            if alert and self.external_device_service:
                self.external_device_service.trigger_alarm(
                    {
                        'incident_type': alert.incident_type,
                        'location': alert.location,
                        'description': alert.description,
                        'alert_id': alert.id
                    },
                    alert.severity
                )
            if alert and self.notification_service:
                self.notification_service.send_notification_to_role(
                    alert.id,
                    'government_security',
                    f"Verified emergency ready for escalation: {alert.incident_type} at {alert.location}"
                )
                self.notification_service.send_notification_to_role(
                    alert.id,
                    'citizen',
                    f"Community alarm verified: {alert.incident_type} reported at {alert.location}. Stay alert and follow safety guidance."
                )
            if alert and self.government_report_service:
                reporter = self.user_service.get_user_by_id(alert.user_id)
                reporter_name = reporter.name if reporter else f"User ID {alert.user_id}"
                verifier_name = f"Security ID {self.current_user.id}"
                txt_path = self.government_report_service.export_txt(alert, reporter_name, verifier_name)
                self.government_report_service.export_pdf(alert, reporter_name, verifier_name)
                if self.notification_service:
                    self.notification_service.send_notification_to_role(
                        alert.id,
                        'government_security',
                        f"Government report generated for Alert #{alert.id}: {txt_path}"
                    )
            if alert and self.alarm_engine:
                self.alarm_engine.trigger_for_alert(alert)
            if alert and self.on_verified_callback:
                self.on_verified_callback(alert)

            response_note = ""
            if response_seconds is not None:
                response_note = "Fast Response" if response_seconds <= 300 else "Delayed Response"
                response_note = f"\nResponse Time: {int(response_seconds)}s ({response_note})"

            messagebox.showinfo("Verification", msg)
            if response_note:
                messagebox.showinfo("Response Intelligence", response_note.strip())
            self._load_alerts()
        else:
            messagebox.showerror("Verification", msg)

    def _reject_selected(self):
        alert_id = self._selected_alert_id()
        if alert_id is None:
            return
        success, msg = self.alert_service.verify_alert(
            alert_id,
            self.current_user.id,
            approved=False,
            note=f"Rejected by {self.current_user.role.replace('_', ' ')}"
        )
        if success:
            messagebox.showinfo("Verification", msg)
            self._load_alerts()
        else:
            messagebox.showerror("Verification", msg)

    def _delete_selected(self):
        try:
            alert_id = self._selected_alert_id()
            if alert_id is None:
                return

            if self.current_user.role not in {'community_security', 'government_security'}:
                messagebox.showerror('Delete Alert', 'Only security roles can delete incident records.')
                return

            confirm = messagebox.askyesno(
                'Delete Alert',
                (
                    f'Permanently delete alert #{alert_id}?\n\n'
                    'This action cannot be undone.'
                ),
            )
            if not confirm:
                return

            success, msg = self.alert_service.delete_alert(alert_id)
            if success:
                messagebox.showinfo('Delete Alert', msg)
                self._load_alerts()
            else:
                messagebox.showerror('Delete Alert', f'Deletion failed: {msg}')
        except Exception as e:
            messagebox.showerror('Delete Alert Error', f'An error occurred while deleting the alert: {str(e)}')

    def _edit_selected(self):
        alert_id = self._selected_alert_id()
        if alert_id is None:
            return

        if not self._is_admin_security():
            messagebox.showerror('Edit Alert', 'Only security admin roles can edit/modify incident reports.')
            return

        alert = self.alert_service.get_alert_by_id(alert_id)
        if not alert:
            messagebox.showerror('Edit Alert', 'Selected report no longer exists.')
            return

        edit_win = tk.Toplevel()
        edit_win.title(f'Edit Report #{alert.id}')
        edit_win.geometry('620x520')

        container = ttk.Frame(edit_win, padding='12')
        container.pack(fill=tk.BOTH, expand=True)

        ttk.Label(container, text=f'Edit / Modify Report #{alert.id}', style='SectionTitle.TLabel').grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 10))

        type_var = tk.StringVar(value=alert.incident_type or '')
        location_var = tk.StringVar(value=alert.location or '')
        severity_var = tk.StringVar(value=(alert.severity or 'medium').lower())
        status_var = tk.StringVar(value=(alert.status or 'pending').lower())
        note_var = tk.StringVar(value=alert.verification_note or '')

        ttk.Label(container, text='Incident Type:').grid(row=1, column=0, sticky='w', pady=5)
        ttk.Entry(container, textvariable=type_var, width=40).grid(row=1, column=1, sticky='ew', pady=5)

        ttk.Label(container, text='Location:').grid(row=2, column=0, sticky='w', pady=5)
        ttk.Entry(container, textvariable=location_var, width=40).grid(row=2, column=1, sticky='ew', pady=5)

        ttk.Label(container, text='Severity:').grid(row=3, column=0, sticky='w', pady=5)
        ttk.Combobox(
            container,
            textvariable=severity_var,
            values=['low', 'medium', 'high', 'critical'],
            state='readonly',
            width=20,
        ).grid(row=3, column=1, sticky='w', pady=5)

        ttk.Label(container, text='Status:').grid(row=4, column=0, sticky='w', pady=5)
        ttk.Combobox(
            container,
            textvariable=status_var,
            values=['pending', 'verified', 'rejected', 'active', 'resolved', 'investigating', 'false_alarm'],
            state='readonly',
            width=20,
        ).grid(row=4, column=1, sticky='w', pady=5)

        ttk.Label(container, text='Verification Note:').grid(row=5, column=0, sticky='w', pady=5)
        ttk.Entry(container, textvariable=note_var, width=40).grid(row=5, column=1, sticky='ew', pady=5)

        ttk.Label(container, text='Description:').grid(row=6, column=0, sticky='nw', pady=5)
        description_box = tk.Text(container, height=12, width=45, wrap=tk.WORD)
        description_box.grid(row=6, column=1, sticky='nsew', pady=5)
        description_box.insert(tk.END, alert.description or '')

        container.columnconfigure(1, weight=1)
        container.rowconfigure(6, weight=1)

        def apply_changes():
            description = description_box.get('1.0', tk.END).strip()
            success, msg = self.alert_service.update_alert(
                alert_id=alert.id,
                incident_type=type_var.get(),
                description=description,
                location=location_var.get(),
                severity=severity_var.get(),
                status=status_var.get(),
                verification_note=note_var.get(),
            )
            if success:
                messagebox.showinfo('Edit Alert', msg)
                edit_win.destroy()
                self._load_alerts()
            else:
                messagebox.showerror('Edit Alert', msg)

        buttons = ttk.Frame(container)
        buttons.grid(row=7, column=0, columnspan=2, sticky='e', pady=(10, 0))
        ttk.Button(buttons, text='Apply Changes', command=apply_changes, style='Primary.TButton').pack(side=tk.LEFT, padx=5)
        ttk.Button(buttons, text='Cancel', command=edit_win.destroy, style='Secondary.TButton').pack(side=tk.LEFT, padx=5)

    def _escalate_selected(self):
        alert_id = self._selected_alert_id()
        if alert_id is None:
            return
        success, msg = self.alert_service.escalate_to_government(
            alert_id,
            note="Escalated by community security"
        )
        if success:
            alert = self.alert_service.get_alert_by_id(alert_id)
            if alert and self.notification_service:
                self.notification_service.send_notification_to_role(
                    alert.id,
                    'government_security',
                    f"Escalated emergency: {alert.incident_type} at {alert.location}"
                )
            messagebox.showinfo("Escalation", msg)
            self._load_alerts()
        else:
            messagebox.showerror("Escalation", msg)

    def _deploy_selected(self):
        alert_id = self._selected_alert_id()
        if alert_id is None:
            return

        alert = self.alert_service.get_alert_by_id(alert_id)
        if not alert:
            messagebox.showerror('Deployment', 'Selected alert no longer exists.')
            return

        if (alert.verification_status or '').lower() != 'verified':
            messagebox.showwarning('Deployment', 'This report must be verified before deployment.')
            return

        deploy_window = tk.Toplevel()
        deploy_window.title(f"Deploy Response - Alert #{alert_id}")
        deploy_window.geometry("500x320")

        ttk.Label(deploy_window, text="Deploy Police and Security Agents", style='SectionTitle.TLabel').pack(pady=(12, 8))

        body = ttk.Frame(deploy_window, padding="12")
        body.pack(fill=tk.BOTH, expand=True)

        police_var = tk.StringVar(value='1')
        security_var = tk.StringVar(value='2')

        ttk.Label(body, text="Police Units:").grid(row=0, column=0, sticky='w', pady=6)
        ttk.Entry(body, textvariable=police_var, width=20).grid(row=0, column=1, sticky='w', pady=6)

        ttk.Label(body, text="Security Agents:").grid(row=1, column=0, sticky='w', pady=6)
        ttk.Entry(body, textvariable=security_var, width=20).grid(row=1, column=1, sticky='w', pady=6)

        ttk.Label(body, text="Deployment Note:").grid(row=2, column=0, sticky='nw', pady=6)
        note_box = tk.Text(body, height=6, width=45)
        note_box.grid(row=2, column=1, sticky='w', pady=6)
        note_box.insert(tk.END, 'Dispatching rapid response team to affected community.')

        def submit_deployment():
            try:
                police_units = int((police_var.get() or '0').strip())
                security_agents = int((security_var.get() or '0').strip())
            except ValueError:
                messagebox.showerror("Deployment", "Police units and security agents must be valid numbers.")
                return

            note = note_box.get('1.0', tk.END).strip()
            ok, message = self.alert_service.deploy_response(
                alert_id=alert_id,
                deployed_by=self.current_user.id,
                agency_role=self.current_user.role,
                police_units=police_units,
                security_agents=security_agents,
                note=note,
            )
            if not ok:
                messagebox.showerror("Deployment", message)
                return

            alert = self.alert_service.get_alert_by_id(alert_id)
            if alert and self.notification_service:
                self.notification_service.send_notification_to_role(
                    alert.id,
                    'citizen',
                    (
                        f"Security deployment update: {police_units} police unit(s) and "
                        f"{security_agents} security agent(s) dispatched to {alert.location}."
                    ),
                )

            messagebox.showinfo("Deployment", message)
            deploy_window.destroy()
            self._load_alerts()

        ttk.Button(body, text="Deploy Now", command=submit_deployment, style='Primary.TButton').grid(row=3, column=1, sticky='e', pady=10)

    def _show_alert_details(self):
        alert_id = self._selected_alert_id()
        if alert_id is None:
            return

        alert = self.alert_service.get_alert_by_id(alert_id)
        if not alert:
            messagebox.showerror("Error", "Alert not found")
            return

        reporter = self.user_service.get_user_by_id(alert.user_id)
        reporter_name = reporter.name if reporter else "Unknown"

        detail_window = tk.Toplevel()
        detail_window.title(f"Alert #{alert.id} Details")
        detail_window.geometry("560x460")

        details_text = tk.Text(detail_window, height=24, width=70)
        details_text.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)

        details = f"""
Alert ID: {alert.id}
Incident Type: {alert.incident_type}
Status: {alert.status.upper()}
Severity: {alert.severity.upper()}

Location: {alert.location}
Street Address: {alert.street_address or 'N/A'}
Zip Code: {alert.zip_code or 'N/A'}
Latitude: {alert.latitude or "N/A"}
Longitude: {alert.longitude or "N/A"}

Reported By: {reporter_name} (ID: {alert.user_id})
Time: {alert.timestamp}

Verification: {(alert.verification_status or 'pending').upper()}
Verification Note: {alert.verification_note or 'N/A'}
Verified By (User ID): {alert.verified_by or 'N/A'}
Verified At: {alert.verified_at or 'N/A'}

Escalated to Government: {'YES' if alert.escalated_to_government else 'NO'}
Escalated At: {alert.escalated_at or 'N/A'}
Photo Evidence: {alert.photo_path or 'N/A'}

Description:
{'-' * 50}
{alert.description}
"""

        documents = self.alert_service.get_alert_documents(alert.id)
        deployments = self.alert_service.get_deployments(alert.id)
        if documents:
            details += "\n\nIdentity/Evidence Documents:\n" + ('-' * 50) + "\n"
            for doc in documents:
                details += (
                    f"- {doc['document_type']}: {doc['file_path']} "
                    f"[{(doc.get('verification_status') or 'pending').upper()}]\n"
                )
        else:
            details += "\n\nIdentity/Evidence Documents:\n- N/A\n"

        if deployments:
            details += "\nDeployment History:\n" + ('-' * 50) + "\n"
            for dep in deployments:
                details += (
                    f"- {dep['deployed_at']} | by user {dep['deployed_by']} ({dep['agency_role']}) | "
                    f"police={dep['police_units']}, security={dep['security_agents']} | "
                    f"note={dep['deployment_note'] or 'N/A'}\n"
                )

        details_text.insert(tk.END, details.strip())
        details_text.config(state=tk.DISABLED)

    def _build_incident_summary(self, alert) -> str:
        reporter = self.user_service.get_user_by_id(alert.user_id)
        reporter_name = reporter.name if reporter else "Unknown"
        summary = (
            "COMMUNITY EMERGENCY INCIDENT SUMMARY\n"
            "=" * 42 + "\n"
            f"Alert ID: {alert.id}\n"
            f"Incident Type: {alert.incident_type}\n"
            f"Severity: {alert.severity.upper()}\n"
            f"Operational Status: {alert.status.upper()}\n"
            f"Verification: {(alert.verification_status or 'pending').upper()}\n"
            f"Escalated to Government: {'YES' if alert.escalated_to_government else 'NO'}\n"
            f"Location: {alert.location}\n"
            f"Street Address: {alert.street_address or 'N/A'}\n"
            f"Zip Code: {alert.zip_code or 'N/A'}\n"
            f"Latitude: {alert.latitude or 'N/A'}\n"
            f"Longitude: {alert.longitude or 'N/A'}\n"
            f"Reported By: {reporter_name} (ID: {alert.user_id})\n"
            f"Reported At: {alert.timestamp}\n"
            f"Verified By: {alert.verified_by or 'N/A'}\n"
            f"Verified At: {alert.verified_at or 'N/A'}\n"
            f"Escalated At: {alert.escalated_at or 'N/A'}\n"
            f"Photo Evidence: {alert.photo_path or 'N/A'}\n"
            "\nDescription:\n"
            + "-" * 42 + "\n"
            + (alert.description or "")
            + "\n"
        )

        documents = self.alert_service.get_alert_documents(alert.id)
        if documents:
            lines = [
                f"- {doc['document_type']} | {doc['file_path']} | {(doc.get('verification_status') or 'pending').upper()}"
                for doc in documents
            ]
            summary += "\nIdentity Documents:\n" + "\n".join(lines) + "\n"

        deployments = self.alert_service.get_deployments(alert.id)
        if deployments:
            dep_lines = [
                (
                    f"- {dep['deployed_at']} | by {dep['agency_role']} user #{dep['deployed_by']} | "
                    f"police={dep['police_units']} | security={dep['security_agents']} | note={dep['deployment_note'] or 'N/A'}"
                )
                for dep in deployments
            ]
            summary += "\nDeployment History:\n" + "\n".join(dep_lines) + "\n"

        return summary

    def _print_selected(self):
        alert_id = self._selected_alert_id()
        if alert_id is None:
            return

        alert = self.alert_service.get_alert_by_id(alert_id)
        if not alert:
            messagebox.showerror("Print", "Selected alert no longer exists.")
            return

        export_dir = os.path.join(os.getcwd(), 'exports')
        os.makedirs(export_dir, exist_ok=True)
        path = os.path.join(export_dir, f"print_incident_{alert.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")

        try:
            with open(path, 'w', encoding='utf-8') as file_obj:
                file_obj.write(self._build_incident_summary(alert))

            if hasattr(os, 'startfile'):
                try:
                    os.startfile(path, 'print')
                    messagebox.showinfo("Print", f"Print job sent.\nSummary saved at:\n{path}")
                    return
                except OSError:
                    pass

            messagebox.showinfo("Print", f"Printable summary generated:\n{path}")
        except OSError as exc:
            messagebox.showerror("Print", f"Failed to generate printable summary: {exc}")

    def _export_selected_pdf(self):
        alert_id = self._selected_alert_id()
        if alert_id is None:
            return

        alert = self.alert_service.get_alert_by_id(alert_id)
        if not alert:
            messagebox.showerror("PDF Export", "Selected alert no longer exists.")
            return

        if not HAS_REPORTLAB:
            messagebox.showwarning(
                "PDF Export",
                "PDF export requires reportlab. Install dependencies and try again."
            )
            return

        export_dir = os.path.join(os.getcwd(), 'exports')
        os.makedirs(export_dir, exist_ok=True)
        path = os.path.join(export_dir, f"incident_{alert.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf")

        try:
            pdf = pdf_canvas.Canvas(path, pagesize=A4)
            page_width, page_height = A4
            y = page_height - 48

            pdf.setFont('Helvetica-Bold', 14)
            pdf.drawString(42, y, f"Incident Summary - Alert #{alert.id}")
            y -= 24

            pdf.setFont('Helvetica', 10)
            for line in self._build_incident_summary(alert).splitlines():
                if y < 50:
                    pdf.showPage()
                    pdf.setFont('Helvetica', 10)
                    y = page_height - 48
                pdf.drawString(42, y, line[:120])
                y -= 14

            pdf.save()
            messagebox.showinfo("PDF Export", f"Incident PDF exported to:\n{path}")
        except Exception as exc:
            messagebox.showerror("PDF Export", f"Failed to export PDF: {exc}")

    def _export_selected(self):
        alert_id = self._selected_alert_id()
        if alert_id is None:
            return
        alert = self.alert_service.get_alert_by_id(alert_id)
        if not alert:
            messagebox.showerror("Export", "Selected alert no longer exists.")
            return

        export_dir = os.path.join(os.getcwd(), 'exports')
        os.makedirs(export_dir, exist_ok=True)
        file_name = f"alert_{alert.id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        path = os.path.join(export_dir, file_name)

        content = (
            f"Alert ID: {alert.id}\n"
            f"Type: {alert.incident_type}\n"
            f"Severity: {alert.severity}\n"
            f"Status: {alert.status}\n"
            f"Location: {alert.location}\n"
            f"Street Address: {alert.street_address or 'N/A'}\n"
            f"Zip Code: {alert.zip_code or 'N/A'}\n"
            f"Description: {alert.description}\n"
            f"Verification: {alert.verification_status}\n"
            f"Escalated: {alert.escalated_to_government}\n"
            f"Timestamp: {alert.timestamp}\n"
        )

        docs = self.alert_service.get_alert_documents(alert.id)
        if docs:
            content += "\nIdentity Documents:\n"
            for doc in docs:
                content += f"- {doc['document_type']} | {doc['file_path']} | {(doc.get('verification_status') or 'pending').upper()}\n"

        deployments = self.alert_service.get_deployments(alert.id)
        if deployments:
            content += "\nDeployment History:\n"
            for dep in deployments:
                content += (
                    f"- {dep['deployed_at']} | by {dep['agency_role']} user #{dep['deployed_by']} | "
                    f"police={dep['police_units']} | security={dep['security_agents']} | note={dep['deployment_note'] or 'N/A'}\n"
                )

        try:
            with open(path, 'w', encoding='utf-8') as file_obj:
                file_obj.write(content)
            messagebox.showinfo("Export", f"Alert exported to:\n{path}")
        except OSError as exc:
            messagebox.showerror("Export", f"Failed to export alert: {exc}")

    def _reset_filters(self, type_var, severity_var, location_var, hours_var, type_combo, scope_var=None):
        type_var.set("All")
        severity_var.set("All")
        location_var.set("")
        hours_var.set("24")
        type_combo.set("All")
        if scope_var is not None:
            scope_var.set('Role Queue')
        self._load_alerts("All", "All", "", "24", scope_var.get() if scope_var else 'Role Queue')

    def create_reporter_console_ui(self, parent, user) -> tk.Frame:
        """Create embeddable reporter console for security roles."""
        self.current_user = user
        frame = ttk.Frame(parent, padding='12')

        ttk.Label(
            frame,
            text='Citizen Reporter Console - View all citizen reports, verify incidents, and deploy response teams',
            style='SectionTitle.TLabel'
        ).pack(anchor='w', padx=4, pady=(4, 8))

        body = ttk.Frame(frame)
        body.pack(fill=tk.BOTH, expand=True, padx=4, pady=(0, 8))

        left = ttk.LabelFrame(body, text='Citizen Reporters', padding='8')
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 6))

        middle = ttk.LabelFrame(body, text='Reported Issues', padding='8')
        middle.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=6)

        right = ttk.LabelFrame(body, text='Issue Details', padding='8')
        right.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(6, 0))

        reporter_tree = ttk.Treeview(
            left,
            columns=('ID', 'Name', 'Location', 'Reports'),
            show='headings',
            height=24
        )
        reporter_tree.heading('ID', text='ID')
        reporter_tree.heading('Name', text='Citizen Name')
        reporter_tree.heading('Location', text='Location')
        reporter_tree.heading('Reports', text='Reports')
        reporter_tree.column('ID', width=55, anchor=tk.CENTER)
        reporter_tree.column('Name', width=170, anchor=tk.W)
        reporter_tree.column('Location', width=150, anchor=tk.W)
        reporter_tree.column('Reports', width=70, anchor=tk.CENTER)
        reporter_scroll = ttk.Scrollbar(left, orient=tk.VERTICAL, command=reporter_tree.yview)
        reporter_tree.configure(yscrollcommand=reporter_scroll.set)
        reporter_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        reporter_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        reports_tree = ttk.Treeview(
            middle,
            columns=('AlertID', 'Type', 'Severity', 'Verification', 'Status', 'Location', 'Time'),
            show='headings',
            height=24
        )
        reports_tree.heading('AlertID', text='Alert #')
        reports_tree.heading('Type', text='Issue Type')
        reports_tree.heading('Severity', text='Severity')
        reports_tree.heading('Verification', text='Verification')
        reports_tree.heading('Status', text='Status')
        reports_tree.heading('Location', text='Location')
        reports_tree.heading('Time', text='Reported At')
        reports_tree.column('AlertID', width=65, anchor=tk.CENTER)
        reports_tree.column('Type', width=180, anchor=tk.W)
        reports_tree.column('Severity', width=80, anchor=tk.CENTER)
        reports_tree.column('Verification', width=100, anchor=tk.CENTER)
        reports_tree.column('Status', width=100, anchor=tk.CENTER)
        reports_tree.column('Location', width=190, anchor=tk.W)
        reports_tree.column('Time', width=140, anchor=tk.W)
        reports_scroll = ttk.Scrollbar(middle, orient=tk.VERTICAL, command=reports_tree.yview)
        reports_tree.configure(yscrollcommand=reports_scroll.set)
        reports_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        reports_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        details_text = tk.Text(right, height=24, wrap=tk.WORD)
        details_scroll = ttk.Scrollbar(right, orient=tk.VERTICAL, command=details_text.yview)
        details_text.configure(yscrollcommand=details_scroll.set)
        details_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        details_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        details_text.config(state=tk.DISABLED)

        self._bind_tree_scrolling(reporter_tree)
        self._bind_tree_scrolling(reports_tree)

        def _scroll_details(event):
            delta = -1 if event.delta > 0 else 1
            details_text.yview_scroll(delta, 'units')
            return 'break'

        details_text.bind('<MouseWheel>', _scroll_details)

        all_alerts = self.alert_service.get_all_alerts(limit=5000)
        citizen_users = self.user_service.get_users_by_role('citizen')
        user_alert_map = {}
        for alert in all_alerts:
            user_alert_map.setdefault(alert.user_id, []).append(alert)

        def refresh_console_data():
            for item in reporter_tree.get_children():
                reporter_tree.delete(item)

            refreshed_alerts = self.alert_service.get_all_alerts(limit=5000)
            user_alert_map.clear()
            for row in refreshed_alerts:
                user_alert_map.setdefault(row.user_id, []).append(row)

            for citizen in citizen_users:
                alerts = user_alert_map.get(citizen.id, [])
                if not alerts:
                    continue
                reporter_tree.insert(
                    '',
                    tk.END,
                    values=(citizen.id, citizen.name, citizen.location, len(alerts))
                )

            for item in reports_tree.get_children():
                reports_tree.delete(item)
            details_text.config(state=tk.NORMAL)
            details_text.delete('1.0', tk.END)
            details_text.config(state=tk.DISABLED)

        refresh_console_data()

        def selected_alert_obj():
            sel = reports_tree.selection()
            if not sel:
                return None
            alert_id = int(reports_tree.item(sel[0], 'values')[0])
            return self.alert_service.get_alert_by_id(alert_id)

        def load_reporter_issues(_event=None):
            for item in reports_tree.get_children():
                reports_tree.delete(item)

            selection = reporter_tree.selection()
            if not selection:
                return
            reporter_id = int(reporter_tree.item(selection[0], 'values')[0])
            alerts = sorted(
                user_alert_map.get(reporter_id, []),
                key=lambda x: x.timestamp or '',
                reverse=True
            )
            for alert in alerts:
                reports_tree.insert(
                    '',
                    tk.END,
                    values=(
                        alert.id,
                        alert.incident_type,
                        (alert.severity or 'medium').upper(),
                        (alert.verification_status or 'pending').upper(),
                        (alert.status or 'pending').upper(),
                        alert.location,
                        (alert.timestamp[:16] if alert.timestamp else 'N/A')
                    )
                )

        def load_issue_details(_event=None):
            alert = selected_alert_obj()
            details_text.config(state=tk.NORMAL)
            details_text.delete('1.0', tk.END)
            if not alert:
                details_text.config(state=tk.DISABLED)
                return

            reporter = self.user_service.get_user_by_id(alert.user_id)
            details_text.insert(
                tk.END,
                (
                    f"Alert ID: {alert.id}\n"
                    f"Reported By: {reporter.name if reporter else 'Unknown'} (User #{alert.user_id})\n"
                    f"Issue Type: {alert.incident_type}\n"
                    f"Severity: {(alert.severity or 'medium').upper()}\n"
                    f"Verification: {(alert.verification_status or 'pending').upper()}\n"
                    f"Status: {(alert.status or 'pending').upper()}\n"
                    f"Location: {alert.location}\n"
                    f"Street Address: {alert.street_address or 'N/A'}\n"
                    f"Zip Code: {alert.zip_code or 'N/A'}\n"
                    f"Reported At: {alert.timestamp or 'N/A'}\n"
                    f"\nDescription:\n{'-' * 45}\n{alert.description or ''}\n"
                )
            )
            details_text.config(state=tk.DISABLED)

        def verify_selected_issue():
            alert = selected_alert_obj()
            if not alert:
                messagebox.showwarning('Verification', 'Select a reported issue to verify.')
                return

            ok, msg = self.alert_service.verify_alert(
                alert_id=alert.id,
                guard_user_id=self.current_user.id,
                approved=True,
                note=f"Verified by {self.current_user.role.replace('_', ' ')} via reporter console",
            )
            if not ok:
                messagebox.showerror('Verification', msg)
                return

            if self.notification_service:
                self.notification_service.send_notification_to_role(
                    alert.id,
                    'citizen',
                    f"Your report #{alert.id} has been verified by {self.current_user.role.replace('_', ' ')}."
                )
            messagebox.showinfo('Verification', msg)
            refresh_console_data()
            load_reporter_issues()
            load_issue_details()
            if self.alerts_tree:
                self._load_alerts()

        def disapprove_selected_issue():
            alert = selected_alert_obj()
            if not alert:
                messagebox.showwarning('Disapprove', 'Select a reported issue to disapprove.')
                return

            ok, msg = self.alert_service.verify_alert(
                alert_id=alert.id,
                guard_user_id=self.current_user.id,
                approved=False,
                note=f"Disapproved by {self.current_user.role.replace('_', ' ')} via reporter console",
            )
            if not ok:
                messagebox.showerror('Disapprove', msg)
                return

            if self.notification_service:
                self.notification_service.send_notification_to_role(
                    alert.id,
                    'citizen',
                    f"Your report #{alert.id} was reviewed and marked as not approved by {self.current_user.role.replace('_', ' ')}."
                )

            messagebox.showinfo('Disapprove', msg)
            refresh_console_data()
            load_reporter_issues()
            load_issue_details()
            if self.alerts_tree:
                self._load_alerts()

        def deploy_selected_issue():
            alert = selected_alert_obj()
            if not alert:
                messagebox.showwarning('Deployment', 'Select a reported issue to deploy response.')
                return

            if (alert.verification_status or '').lower() != 'verified':
                messagebox.showwarning('Deployment', 'Issue must be verified before deployment.')
                return

            deploy_window = tk.Toplevel(frame.winfo_toplevel())
            deploy_window.title(f'Deploy Response - Alert #{alert.id}')
            deploy_window.geometry('480x300')

            police_var = tk.StringVar(value='1')
            security_var = tk.StringVar(value='2')

            deploy_body = ttk.Frame(deploy_window, padding='12')
            deploy_body.pack(fill=tk.BOTH, expand=True)

            ttk.Label(deploy_body, text='Police Units:').grid(row=0, column=0, sticky='w', pady=6)
            ttk.Entry(deploy_body, textvariable=police_var, width=18).grid(row=0, column=1, sticky='w', pady=6)

            ttk.Label(deploy_body, text='Vigilante/Security Agents:').grid(row=1, column=0, sticky='w', pady=6)
            ttk.Entry(deploy_body, textvariable=security_var, width=18).grid(row=1, column=1, sticky='w', pady=6)

            ttk.Label(deploy_body, text='Deployment Note:').grid(row=2, column=0, sticky='nw', pady=6)
            note_box = tk.Text(deploy_body, height=5, width=40)
            note_box.grid(row=2, column=1, sticky='w', pady=6)
            note_box.insert(tk.END, 'Deploying security and police to affected community.')

            def submit_deploy():
                try:
                    police = int((police_var.get() or '0').strip())
                    security = int((security_var.get() or '0').strip())
                except ValueError:
                    messagebox.showerror('Deployment', 'Police and security values must be numbers.')
                    return

                ok, msg = self.alert_service.deploy_response(
                    alert_id=alert.id,
                    deployed_by=self.current_user.id,
                    agency_role=self.current_user.role,
                    police_units=police,
                    security_agents=security,
                    note=note_box.get('1.0', tk.END).strip(),
                )
                if not ok:
                    messagebox.showerror('Deployment', msg)
                    return

                if self.notification_service:
                    self.notification_service.send_notification_to_role(
                        alert.id,
                        'citizen',
                        (
                            f"Response deployed to your community: police={max(0, police)}, "
                            f"security/vigilante={max(0, security)} for report #{alert.id}."
                        )
                    )

                messagebox.showinfo('Deployment', msg)
                deploy_window.destroy()
                if self.alerts_tree:
                    self._load_alerts()
                refresh_console_data()
                load_issue_details()

            ttk.Button(deploy_body, text='Deploy Response', command=submit_deploy, style='Primary.TButton').grid(row=3, column=1, sticky='e', pady=10)

        def delete_selected_issue():
            alert = selected_alert_obj()
            if not alert:
                messagebox.showwarning('Delete', 'Select a reported issue to delete.')
                return

            if self.current_user.role not in {'community_security', 'government_security'}:
                messagebox.showerror('Delete', 'Only admin security roles can delete or remove reports.')
                return

            confirm = messagebox.askyesno(
                'Delete Report Issue',
                f'Permanently delete report issue #{alert.id}? This cannot be undone.',
            )
            if not confirm:
                return

            ok, msg = self.alert_service.delete_alert(alert.id)
            if not ok:
                messagebox.showerror('Delete', msg)
                return

            if self.notification_service:
                self.notification_service.send_notification_to_role(
                    alert.id,
                    'community_security',
                    f'Report issue #{alert.id} was deleted by {self.current_user.role.replace("_", " ")}.',
                )
                self.notification_service.send_notification_to_role(
                    alert.id,
                    'government_security',
                    f'Report issue #{alert.id} was deleted by {self.current_user.role.replace("_", " ")}.',
                )

            messagebox.showinfo('Delete', msg)
            refresh_console_data()
            load_reporter_issues()
            load_issue_details()
            if self.alerts_tree:
                self._load_alerts()

        def remove_selected_issue():
            delete_selected_issue()

        controls = ttk.Frame(frame)
        controls.pack(fill=tk.X, padx=4, pady=(2, 2))
        ttk.Button(controls, text='Verify Selected Issue', command=verify_selected_issue, style='Primary.TButton').pack(side=tk.LEFT, padx=4)
        ttk.Button(controls, text='Disapprove Selected Issue', command=disapprove_selected_issue, style='Secondary.TButton').pack(side=tk.LEFT, padx=4)
        ttk.Button(controls, text='Deploy to Affected Community', command=deploy_selected_issue, style='Primary.TButton').pack(side=tk.LEFT, padx=4)
        ttk.Button(controls, text='Delete Selected Issue', command=delete_selected_issue, style='Secondary.TButton').pack(side=tk.LEFT, padx=4)
        ttk.Button(controls, text='Remove Selected Issue', command=remove_selected_issue, style='Secondary.TButton').pack(side=tk.LEFT, padx=4)
        ttk.Button(controls, text='Refresh', command=refresh_console_data, style='Secondary.TButton').pack(side=tk.RIGHT, padx=4)

        reports_menu = tk.Menu(reports_tree, tearoff=0)
        reports_menu.add_command(label='Verify Selected Issue', command=verify_selected_issue)
        reports_menu.add_command(label='Disapprove Selected Issue', command=disapprove_selected_issue)
        reports_menu.add_command(label='Delete Selected Issue', command=delete_selected_issue)
        reports_menu.add_command(label='Remove Selected Issue', command=remove_selected_issue)
        reports_menu.add_separator()
        reports_menu.add_command(label='View Issue Details', command=load_issue_details)
        reports_menu.add_command(label='Deploy to Affected Community', command=deploy_selected_issue)

        def _on_reports_right_click(event):
            row_id = reports_tree.identify_row(event.y)
            if not row_id:
                return
            reports_tree.selection_set(row_id)
            reports_tree.focus(row_id)
            try:
                reports_menu.tk_popup(event.x_root, event.y_root)
            finally:
                reports_menu.grab_release()

        reporter_tree.bind('<<TreeviewSelect>>', load_reporter_issues)
        reports_tree.bind('<<TreeviewSelect>>', load_issue_details)
        reports_tree.bind('<Button-3>', _on_reports_right_click)

        return frame

    def _open_reporter_console(self):
        if self.current_user.role not in {'community_security', 'government_security'}:
            messagebox.showwarning('Security Console', 'Only security officers can access the reporter console.')
            return

        window = tk.Toplevel()
        window.title('Citizen Reporter Console')
        window.geometry('1180x680')
        content = self.create_reporter_console_ui(window, self.current_user)
        content.pack(fill=tk.BOTH, expand=True)
