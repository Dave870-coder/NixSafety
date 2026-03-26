"""
Notifications UI Module
Handles notification display and management
"""

import tkinter as tk
from tkinter import ttk, messagebox
from services import NotificationService, AlertService, UserService

class NotificationsUI:
    """Notifications management interface"""
    
    def __init__(self, notification_service: NotificationService,
                 alert_service: AlertService,
                 user_service: UserService):
        """
        Initialize notifications UI
        
        Args:
            notification_service: NotificationService instance
            alert_service: AlertService instance
            user_service: UserService instance
        """
        self.notification_service = notification_service
        self.alert_service = alert_service
        self.user_service = user_service
        self.current_user = None
        self.notifications_tree = None
        self.search_var = None
    
    def create_notifications_ui(self, parent, user) -> tk.Frame:
        """
        Create notifications UI frame
        
        Args:
            parent: Parent widget
            user: Current logged-in user
            
        Returns:
            Frame with notifications widgets
        """
        self.current_user = user
        
        notif_frame = ttk.Frame(parent, padding="20")
        
        # Title with unread count
        unread_count = self.notification_service.get_unread_count(user.id)
        title = ttk.Label(
            notif_frame,
            text=f"🔔 Notifications ({unread_count} unread)",
            style='SectionTitle.TLabel'
        )
        title.pack(pady=(4, 8), anchor=tk.W)

        subtitle = ttk.Label(
            notif_frame,
            text="Track community alerts, read status, and verification updates.",
            style='Subtle.TLabel'
        )
        subtitle.pack(fill=tk.X, pady=(0, 10), anchor=tk.W)
        
        # Filter frame
        filter_frame = ttk.LabelFrame(notif_frame, text="Notification Controls", padding="8", style='Card.TLabelframe')
        filter_frame.pack(fill=tk.X, pady=10)

        self.search_var = tk.StringVar()
        ttk.Label(filter_frame, text="Search:").pack(side=tk.LEFT, padx=5)
        ttk.Entry(filter_frame, textvariable=self.search_var, width=28).pack(side=tk.LEFT, padx=5)
        ttk.Button(filter_frame, text="Find", command=self._search_notification).pack(side=tk.LEFT, padx=5)
        
        unread_var = tk.BooleanVar(value=False)
        unread_check = ttk.Checkbutton(filter_frame, text="Show unread only",
                                      variable=unread_var,
                                      command=lambda: self._load_notifications(unread_var.get()))
        unread_check.pack(side=tk.LEFT, padx=5)

        refresh_btn = ttk.Button(filter_frame, text="Refresh", command=lambda: self._load_notifications(unread_var.get()))
        refresh_btn.pack(side=tk.LEFT, padx=5)
        
        mark_all_btn = ttk.Button(filter_frame, text="Mark all as read",
                                 command=self._mark_all_as_read)
        mark_all_btn.pack(side=tk.LEFT, padx=5)
        
        # Scrollbars
        tree_frame = ttk.Frame(notif_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        h_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        
        # Tree view
        self.notifications_tree = ttk.Treeview(
            tree_frame,
            columns=('Status', 'Alert ID', 'Type', 'Location', 'Time'),
            height=15,
            yscrollcommand=scrollbar.set,
            xscrollcommand=h_scrollbar.set
        )
        
        self.notifications_tree.column('#0', width=300, stretch=tk.YES)
        self.notifications_tree.column('Status', anchor=tk.CENTER, width=60)
        self.notifications_tree.column('Alert ID', anchor=tk.CENTER, width=60)
        self.notifications_tree.column('Type', anchor=tk.W, width=120)
        self.notifications_tree.column('Location', anchor=tk.W, width=120)
        self.notifications_tree.column('Time', anchor=tk.W, width=120)
        
        self.notifications_tree.heading('#0', text='Message', anchor=tk.W)
        self.notifications_tree.heading('Status', text='Status', anchor=tk.CENTER)
        self.notifications_tree.heading('Alert ID', text='Alert ID', anchor=tk.CENTER)
        self.notifications_tree.heading('Type', text='Type', anchor=tk.W)
        self.notifications_tree.heading('Location', text='Location', anchor=tk.W)
        self.notifications_tree.heading('Time', text='Time', anchor=tk.W)
        
        self.notifications_tree.pack(fill=tk.BOTH, expand=True)
        
        scrollbar.config(command=self.notifications_tree.yview)
        h_scrollbar.config(command=self.notifications_tree.xview)
        self._bind_tree_scrolling(self.notifications_tree)
        
        # Right-click menu
        self.notifications_tree.bind('<Button-3>', self._show_context_menu)
        self.notifications_tree.bind('<Double-1>', lambda _e: self._open_selected_alert())
        
        # Load notifications
        self._load_notifications(False)
        
        return notif_frame
    
    def _load_notifications(self, unread_only: bool = False):
        """Load and display notifications"""
        
        # Clear tree
        for item in self.notifications_tree.get_children():
            self.notifications_tree.delete(item)
        
        notifications = self.notification_service.get_user_notifications(
            self.current_user.id,
            unread_only=unread_only
        )
        
        for notif in notifications:
            alert = self.alert_service.get_alert_by_id(notif.alert_id)
            
            status = "✓ Read" if notif.is_read else "⚠ Unread"
            alert_type = alert.incident_type if alert else "Unknown"
            location = alert.location if alert else "Unknown"
            
            time_str = notif.sent_at[:16] if notif.sent_at else "N/A"
            
            # Tag by read-state and verification severity
            tag = "unread" if not notif.is_read else "read"
            if alert and (alert.verification_status or '').lower() == 'verified':
                sev = (alert.severity or 'medium').lower()
                tag = f"verified_{sev}"
            
            self.notifications_tree.insert(
                '',
                tk.END,
                text=notif.message,
                values=(status, notif.alert_id, alert_type, location, time_str),
                tags=(tag,)
            )
        
        # Configure tags
        self.notifications_tree.tag_configure('unread', background='#fffbeb', foreground='#92400e')
        self.notifications_tree.tag_configure('read', background='#ffffff', foreground='#64748b')
        self.notifications_tree.tag_configure('verified_high', background='#ffe4e6', foreground='#9f1239')
        self.notifications_tree.tag_configure('verified_critical', background='#7f1d1d', foreground='#ffffff')
        self.notifications_tree.tag_configure('verified_medium', background='#fef3c7', foreground='#92400e')
        self.notifications_tree.tag_configure('verified_low', background='#dcfce7', foreground='#14532d')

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
    
    def _show_context_menu(self, event):
        """Show right-click context menu"""
        selection = self.notifications_tree.selection()
        if not selection:
            return
        
        menu = tk.Menu(self.notifications_tree, tearoff=0)
        menu.add_command(label="Mark as read", 
                        command=lambda: self._mark_as_read(selection[0]))
        menu.add_command(label="Delete",
                        command=lambda: self._delete_notification(selection[0]))
        menu.add_separator()
        menu.add_command(label="View alert details",
                        command=lambda: self._view_alert(selection[0]))
        
        menu.post(event.x_root, event.y_root)
    
    def _mark_as_read(self, item):
        """Mark a notification as read"""
        values = self.notifications_tree.item(item, 'values')
        
        # Find notification ID by message
        message = self.notifications_tree.item(item, 'text')
        notifications = self.notification_service.get_user_notifications(self.current_user.id)
        
        for notif in notifications:
            if notif.message == message:
                success, msg = self.notification_service.mark_as_read(notif.id)
                if success:
                    self._load_notifications()
                    messagebox.showinfo("Success", msg)
                else:
                    messagebox.showerror("Error", msg)
                break
    
    def _mark_all_as_read(self):
        """Mark all notifications as read"""
        success, msg = self.notification_service.mark_all_as_read(self.current_user.id)
        if success:
            self._load_notifications()
            messagebox.showinfo("Success", msg)
        else:
            messagebox.showerror("Error", msg)
    
    def _delete_notification(self, item):
        """Delete a notification"""
        if not messagebox.askyesno("Confirm", "Delete this notification?"):
            return
        
        message = self.notifications_tree.item(item, 'text')
        notifications = self.notification_service.get_user_notifications(self.current_user.id)
        
        for notif in notifications:
            if notif.message == message:
                success, msg = self.notification_service.delete_notification(notif.id)
                if success:
                    self._load_notifications()
                    messagebox.showinfo("Success", msg)
                else:
                    messagebox.showerror("Error", msg)
                break
    
    def _view_alert(self, item):
        """View alert details for the notification"""
        values = self.notifications_tree.item(item, 'values')
        alert_id = int(values[1])
        
        alert = self.alert_service.get_alert_by_id(alert_id)
        if not alert:
            messagebox.showerror("Error", "Alert not found")
            return
        
        # Show details window
        detail_window = tk.Toplevel()
        detail_window.title(f"Alert #{alert.id} Details")
        detail_window.geometry("500x400")
        
        details_text = tk.Text(detail_window, height=20, width=60)
        details_text.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        
        reporter = self.user_service.get_user_by_id(alert.user_id)
        reporter_name = reporter.name if reporter else "Unknown"
        
        details = f"""
Alert ID: {alert.id}
Incident Type: {alert.incident_type}
Status: {alert.status.upper()}
Severity: {alert.severity.upper()}

Location: {alert.location}
Latitude: {alert.latitude or "N/A"}
Longitude: {alert.longitude or "N/A"}

Reported By: {reporter_name} (ID: {alert.user_id})
Time: {alert.timestamp}

Description:
{'-' * 50}
{alert.description}
"""
        
        details_text.insert(tk.END, details.strip())
        details_text.config(state=tk.DISABLED)

    def _open_selected_alert(self):
        selection = self.notifications_tree.selection()
        if selection:
            self._view_alert(selection[0])

    def _search_notification(self):
        keyword = (self.search_var.get() if self.search_var else '').strip().lower()
        if not keyword:
            return

        for item in self.notifications_tree.get_children():
            text = self.notifications_tree.item(item, 'text').lower()
            values = self.notifications_tree.item(item, 'values')
            haystack = text + " " + " ".join(str(v).lower() for v in values)
            if keyword in haystack:
                self.notifications_tree.selection_set(item)
                self.notifications_tree.focus(item)
                self.notifications_tree.see(item)
                return

        messagebox.showinfo("Search", "No notification matched your search text.")
