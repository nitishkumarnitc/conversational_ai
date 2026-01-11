#!/bin/bash

echo "=== Python 3.11 Environment Setup ==="
echo

# Check if Python 3.11 is available
if ! command -v python3.11 &> /dev/null; then
    echo "❌ Python 3.11 not found!"
    echo "Please install Python 3.11 first:"
    echo "  - macOS: brew install python@3.11"
    echo "  - Linux: sudo apt install python3.11 python3.11-venv"
    exit 1
fi

echo "✓ Found Python 3.11: $(python3.11 --version)"
echo

# Remove old virtual environment if it exists and is wrong Python version
if [ -d ".venv" ]; then
    VENV_PYTHON_VERSION=$(.venv/bin/python --version 2>&1)
    if [[ $VENV_PYTHON_VERSION == *"3.11"* ]]; then
        echo "✓ Virtual environment already uses Python 3.11"
        echo "  Keeping existing .venv"
    else
        echo "⚠ Virtual environment uses: $VENV_PYTHON_VERSION"
        echo "  Removing and recreating with Python 3.11..."
        rm -rf .venv
    fi
fi

# Create virtual environment with Python 3.11 if needed
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment with Python 3.11..."
    python3.11 -m venv .venv
    echo "✓ Virtual environment created"
fi

echo
echo "Activating virtual environment..."
source .venv/bin/activate

echo "✓ Using: $(python --version)"
echo

# Upgrade pip
echo "Upgrading pip..."
python -m pip install --upgrade pip > /dev/null 2>&1
echo "✓ pip upgraded"

echo
echo "Installing dependencies from requirements.txt..."
pip install -r requirements.txt

echo
echo "=== Setup Complete ==="
echo
echo "Virtual environment is ready with Python 3.11"
echo "To activate in your terminal, run:"
echo "  source .venv/bin/activate"
echo
