#!/usr/bin/env python3
"""
NixSafety Enhanced Launcher
Provides robust startup with error handling, dependency checking, and cross-platform support.
"""

import os
import sys
import subprocess
import importlib
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
VENV_DIR = PROJECT_ROOT / '.venv'


class Colors:
    """Terminal color codes for output."""
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

    @staticmethod
    def colored(text, color):
        """Return colored text, or plain on Windows if not supported."""
        if os.name == 'nt':
            return text
        return f"{color}{text}{Colors.RESET}"


def print_status(msg: str, status: str = "info"):
    """Print status message."""
    if status == "success":
        prefix = Colors.colored("[OK]", Colors.GREEN)
    elif status == "warning":
        prefix = Colors.colored("[WARNING]", Colors.YELLOW)
    elif status == "error":
        prefix = Colors.colored("[ERROR]", Colors.RED)
    else:
        prefix = Colors.colored("[INFO]", Colors.BLUE)
    
    print(f"{prefix} {msg}")


def check_python_version():
    """Verify Python 3.9+ is being used."""
    if sys.version_info < (3, 9):
        print_status(f"Python 3.9+ required, but {sys.version_info.major}.{sys.version_info.minor} found", "error")
        return False
    print_status(f"Python {sys.version_info.major}.{sys.version_info.minor} detected", "success")
    return True


def check_venv():
    """Check if virtual environment exists and suggest activation."""
    if VENV_DIR.exists() and (VENV_DIR / ('Scripts' if os.name == 'nt' else 'bin')).exists():
        print_status("Virtual environment detected", "success")
        return True
    
    print_status("Virtual environment not found at .venv", "warning")
    print_status("Would you like to create and activate it? (y/n): ", "info")
    return False


def check_dependencies():
    """Verify critical dependencies are installed."""
    required_packages = [
        'tkinter',  # Built-in, skip
        'sqlite3',  # Built-in, skip
    ]
    
    optional_packages = {
        'tkinterdnd2': 'Drag-and-drop support',
        'PIL': 'Image processing (for icon loading)',
        'requests': 'HTTP requests for APIs',
    }
    
    print_status("Checking dependencies...", "info")
    
    missing = []
    for pkg_name, pkg_desc in optional_packages.items():
        try:
            # Handle PIL special case (import as PIL but install as Pillow)
            import_name = 'PIL' if pkg_name == 'PIL' else pkg_name
            importlib.import_module(import_name)
            print_status(f"{pkg_name}: installed", "success")
        except ImportError:
            print_status(f"{pkg_name}: missing ({pkg_desc})", "warning")
            missing.append(pkg_name)
    
    if missing:
        print_status(f"Missing optional packages: {', '.join(missing)}", "warning")
        print_status("Install with: pip install tkinterdnd2 pillow requests", "info")
    
    return True


def load_config():
    """Load environment configuration."""
    config_files = [
        PROJECT_ROOT / '.env.local',
        PROJECT_ROOT / '.env',
    ]
    
    for config_file in config_files:
        if config_file.exists():
            try:
                with open(config_file) as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#') and '=' in line:
                            key, val = line.split('=', 1)
                            os.environ[key.strip()] = val.strip()
                print_status(f"Loaded config from {config_file.name}", "success")
                return
            except Exception as e:
                print_status(f"Failed to load config: {e}", "warning")
    
    print_status("Using default configuration", "info")


def launch_app():
    """Launch the NixSafety application."""
    print_status("Starting NixSafety Emergency Alert System...", "info")
    print()
    
    try:
        # Change to project directory
        os.chdir(PROJECT_ROOT)
        sys.path.insert(0, str(PROJECT_ROOT))
        
        # Import and start app
        from app import main, EmergencyAlertApp
        main()
        
    except ImportError as e:
        print_status(f"Import error: {e}", "error")
        print_status("Make sure all dependencies are installed: pip install -r requirements.txt", "warning")
        sys.exit(1)
    except Exception as e:
        print_status(f"Failed to start application: {e}", "error")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def main():
    """Main launcher entrypoint."""
    print(f"\n{Colors.colored('NixSafety Emergency Alert System Launcher', Colors.BOLD)}\n")
    
    # Validate runtime version before importing app modules.
    if not check_python_version():
        sys.exit(1)
    
    # Detect virtual environment availability.
    check_venv()
    
    # Load .env-style configuration overrides.
    load_config()
    
    # Warn about optional packages while keeping launch non-blocking.
    check_dependencies()
    
    print()
    
    # Start GUI application after preflight checks.
    launch_app()


if __name__ == '__main__':
    main()
