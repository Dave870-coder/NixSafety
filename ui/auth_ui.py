"""
Authentication UI Module
Handles user login and registration interface
"""

import tkinter as tk
from tkinter import ttk, messagebox
from services import UserService

class AuthenticationUI:
    """User authentication interface"""

    ROLE_OPTIONS = {
        "Citizen": "citizen",
        "Community Security Guard": "community_security",
        "Government Security Service": "government_security"
    }

    ROLE_COLORS = {
        "Citizen": "#0f766e",
        "Community Security Guard": "#b42318",
        "Government Security Service": "#1d4ed8"
    }
    
    def __init__(self, parent, user_service: UserService):
        """
        Initialize authentication UI
        
        Args:
            parent: Parent widget
            user_service: UserService instance
        """
        self.parent = parent
        self.user_service = user_service
        self.current_user = None
        self.auth_frame = None
    
    def create_auth_ui(self) -> tk.Frame:
        """
        Create authentication UI frame
        
        Returns:
            Frame with auth widgets
        """
        self.auth_frame = ttk.Frame(self.parent, style='Main.TFrame')
        outer = ttk.Frame(self.auth_frame, style='Main.TFrame', padding="20")
        outer.pack(fill=tk.BOTH, expand=True)

        shell = ttk.Frame(outer, style='Main.TFrame')
        shell.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(
            shell,
            text="🚨 Community Emergency Alert System",
            style='SectionTitle.TLabel'
        )
        title_label.pack(pady=20)

        subtitle_label = ttk.Label(
            shell,
            text="Unified platform for Citizens, Community Security, and Government Security",
            style='Subtle.TLabel'
        )
        subtitle_label.pack(pady=(0, 10))

        panel = ttk.LabelFrame(shell, text="Access Portal", padding="12", style='Card.TLabelframe')
        panel.pack(fill=tk.BOTH, expand=True, padx=40, pady=(8, 12))
        
        # Create notebook for login/register tabs
        notebook = ttk.Notebook(panel)
        notebook.pack(padx=6, pady=6, fill=tk.BOTH, expand=True)
        
        # Login tab
        login_frame = ttk.Frame(notebook)
        notebook.add(login_frame, text="Login")
        self._create_login_form(login_frame)
        
        # Register tab
        register_frame = ttk.Frame(notebook)
        notebook.add(register_frame, text="Register")
        self._create_register_form(register_frame)
        
        return self.auth_frame
    
    def _create_login_form(self, parent):
        """Create login form"""
        
        form_frame = ttk.Frame(parent, padding="20")
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        # Login name
        ttk.Label(form_frame, text="Name:").grid(row=0, column=0, sticky='w', pady=10)
        name_var = tk.StringVar()
        name_entry = ttk.Entry(form_frame, textvariable=name_var, width=30)
        name_entry.grid(row=0, column=1, sticky='ew', pady=10)
        
        # Password
        ttk.Label(form_frame, text="Password:").grid(row=1, column=0, sticky='w', pady=10)
        password_var = tk.StringVar()
        password_entry = ttk.Entry(form_frame, textvariable=password_var, width=30, show="*")
        password_entry.grid(row=1, column=1, sticky='ew', pady=10)

        # Role
        ttk.Label(form_frame, text="Platform:").grid(row=2, column=0, sticky='w', pady=10)
        role_label_to_value = list(self.ROLE_OPTIONS.keys())
        role_var = tk.StringVar(value=role_label_to_value[0])
        role_combo = ttk.Combobox(
            form_frame,
            textvariable=role_var,
            values=role_label_to_value,
            state='readonly',
            width=30
        )
        role_combo.grid(row=2, column=1, sticky='ew', pady=10)

        role_badge = tk.Label(
            form_frame,
            text="Citizen",
            bg=self.ROLE_COLORS["Citizen"],
            fg="#ffffff",
            padx=8,
            pady=4
        )
        role_badge.grid(row=2, column=2, padx=8)

        def update_role_badge(_event=None):
            selected_label = role_var.get()
            role_badge.config(
                text=selected_label,
                bg=self.ROLE_COLORS.get(selected_label, '#334155')
            )

        role_combo.bind('<<ComboboxSelected>>', update_role_badge)
        
        # Login button
        def login():
            name = name_var.get().strip()
            password = password_var.get()
            
            if not name or not password:
                messagebox.showerror("Error", "Name and password required")
                return
            
            selected_role = self.ROLE_OPTIONS.get(role_var.get(), 'citizen')
            user = self.user_service.authenticate_user(name, password, selected_role)
            if user:
                self.current_user = user
                friendly_role = role_var.get()
                messagebox.showinfo("Success", f"Welcome to {friendly_role} dashboard, {user.name}!")
                # Trigger callback if it exists
                if hasattr(self.parent, 'on_auth_success'):
                    self.parent.on_auth_success(user)
            else:
                messagebox.showerror("Error", "Invalid name, password, or platform")
        
        login_button = ttk.Button(form_frame, text="Login", command=login)
        login_button.grid(row=3, column=1, sticky='e', pady=20)
        
        form_frame.columnconfigure(1, weight=1)
    
    def _create_register_form(self, parent):
        """Create registration form"""
        
        form_frame = ttk.Frame(parent, padding="20")
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        # Name
        ttk.Label(form_frame, text="Full Name:").grid(row=0, column=0, sticky='w', pady=10)
        name_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=name_var, width=30).grid(row=0, column=1, sticky='ew', pady=10)
        
        # Email
        ttk.Label(form_frame, text="Email:").grid(row=1, column=0, sticky='w', pady=10)
        email_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=email_var, width=30).grid(row=1, column=1, sticky='ew', pady=10)
        
        # Phone
        ttk.Label(form_frame, text="Phone:").grid(row=2, column=0, sticky='w', pady=10)
        phone_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=phone_var, width=30).grid(row=2, column=1, sticky='ew', pady=10)
        
        # Location
        ttk.Label(form_frame, text="Location:").grid(row=3, column=0, sticky='w', pady=10)
        location_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=location_var, width=30).grid(row=3, column=1, sticky='ew', pady=10)
        
        # Password
        ttk.Label(form_frame, text="Password:").grid(row=4, column=0, sticky='w', pady=10)
        password_var = tk.StringVar()
        ttk.Entry(form_frame, textvariable=password_var, width=30, show="*").grid(row=4, column=1, sticky='ew', pady=10)

        # Role / platform
        ttk.Label(form_frame, text="Register As:").grid(row=5, column=0, sticky='w', pady=10)
        role_label_to_value = list(self.ROLE_OPTIONS.keys())
        role_var = tk.StringVar(value=role_label_to_value[0])
        ttk.Combobox(
            form_frame,
            textvariable=role_var,
            values=role_label_to_value,
            state='readonly',
            width=30
        ).grid(row=5, column=1, sticky='ew', pady=10)
        
        # Register button
        def register():
            name = name_var.get().strip()
            email = email_var.get().strip()
            phone = phone_var.get().strip()
            location = location_var.get().strip()
            password = password_var.get()
            
            if not all([name, email, phone, location, password]):
                messagebox.showerror("Error", "All fields required")
                return
            
            selected_role = self.ROLE_OPTIONS.get(role_var.get(), 'citizen')
            success, message = self.user_service.register_user(
                name,
                email,
                phone,
                location,
                password,
                selected_role
            )
            messagebox.showinfo("Result" if success else "Error", message)
            
            if success:
                # Clear form
                name_var.set("")
                email_var.set("")
                phone_var.set("")
                location_var.set("")
                password_var.set("")
                role_var.set(role_label_to_value[0])
        
        register_button = ttk.Button(form_frame, text="Register", command=register)
        register_button.grid(row=6, column=1, sticky='e', pady=20)

        hint = ttk.Label(
            form_frame,
            text="Tip: Choose the correct platform role before logging in.",
            style='Subtle.TLabel'
        )
        hint.grid(row=7, column=0, columnspan=2, sticky='w', pady=(0, 4))
        
        form_frame.columnconfigure(1, weight=1)
    
    def show_auth_ui(self):
        """Show authentication UI"""
        if self.auth_frame:
            self.auth_frame.pack(fill=tk.BOTH, expand=True)
    
    def hide_auth_ui(self):
        """Hide authentication UI"""
        if self.auth_frame:
            self.auth_frame.pack_forget()
