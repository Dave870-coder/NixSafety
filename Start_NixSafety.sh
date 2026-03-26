#!/bin/bash

# NixSafety Enhanced Launcher for Linux/macOS
# This script provides robust startup with environment setup

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo ""
echo -e "${BLUE}🚨 NixSafety Emergency Alert System Launcher${NC}"
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}✗ Python 3 is not installed${NC}"
    echo "Please install Python 3.9+ using your package manager:"
    echo "  Ubuntu/Debian: sudo apt install python3 python3-venv python3-tk"
    echo "  macOS: brew install python3 python-tk"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo -e "${GREEN}✓ Python ${PYTHON_VERSION} detected${NC}"

# Check for virtual environment
if [ -d ".venv" ]; then
    echo -e "${GREEN}✓ Virtual environment found${NC}"
    source .venv/bin/activate
    echo -e "${GREEN}✓ Virtual environment activated${NC}"
else
    echo -e "${YELLOW}⚠ Virtual environment not found${NC}"
    echo "To create one: python3 -m venv .venv"
fi

# Check and install dependencies
echo -e "${BLUE}• Checking dependencies...${NC}"
if [ -f "requirements.txt" ]; then
    pip install -q --upgrade pip setuptools wheel 2>/dev/null || true
    pip install -q -r requirements.txt 2>/dev/null || true
    echo -e "${GREEN}✓ Dependencies checked${NC}"
fi

# Check for Tkinter (often needs separate installation)
if ! python3 -c "import tkinter" 2>/dev/null; then
    echo -e "${YELLOW}⚠ Tkinter not found. Installing...${NC}"
    if command -v apt-get &> /dev/null; then
        sudo apt-get install -y python3-tk 2>/dev/null || true
    elif command -v brew &> /dev/null; then
        echo "Please reinstall Python with Tkinter: brew reinstall python3"
    fi
fi

# Set environment variables
export PYTHONIOENCODING=utf-8
export PYTHONUNBUFFERED=1

# Launch the application
echo -e "${BLUE}• Starting NixSafety Emergency Alert System...${NC}"
echo ""

python3 app.py

# Check exit code
if [ $? -ne 0 ]; then
    echo ""
    echo -e "${RED}✗ Application exited with error${NC}"
    echo "Check the output above for details"
    exit 1
fi
