#!/bin/bash

# MIDI Robots Launcher Script
# Double-click this file to run the ML music generation system

# Get the directory where this script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

echo "========================================="
echo "  MIDI Robots - ML Music Generation"
echo "========================================="
echo ""

# Find compatible Python version (3.10-3.12)
PYTHON_CMD=""

if command -v python3.12 &> /dev/null; then
    PYTHON_CMD="python3.12"
    echo "Found Python 3.12: $(python3.12 --version)"
elif command -v python3.11 &> /dev/null; then
    PYTHON_CMD="python3.11"
    echo "Found Python 3.11: $(python3.11 --version)"
elif command -v python3.10 &> /dev/null; then
    PYTHON_CMD="python3.10"
    echo "Found Python 3.10: $(python3.10 --version)"
elif command -v python3 &> /dev/null; then
    PYTHON_MAJOR=$(python3 -c 'import sys; print(sys.version_info.major)' 2>/dev/null)
    PYTHON_MINOR=$(python3 -c 'import sys; print(sys.version_info.minor)' 2>/dev/null)

    if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 10 ] && [ "$PYTHON_MINOR" -le 12 ]; then
        PYTHON_CMD="python3"
        echo "Found compatible Python: $(python3 --version)"
    else
        echo "Error: Python $(python3 --version) detected."
        echo "MIDI Robots requires Python 3.10-3.12."
        echo ""
        echo "Please install Python 3.12:"
        echo "  brew install python@3.12"
        echo ""
        read -p "Press Enter to exit..."
        exit 1
    fi
else
    echo "Error: No compatible Python found."
    echo "Please install Python 3.12:"
    echo "  brew install python@3.12"
    echo ""
    read -p "Press Enter to exit..."
    exit 1
fi

echo ""

# Check if Node.js is installed (needed for ML inference server)
if ! command -v node &> /dev/null; then
    echo "Warning: Node.js is not installed."
    echo "Node.js is required for ML model inference."
    echo "Install with: brew install node"
    echo ""
    echo "The system will run with the algorithmic fallback generator."
    echo ""
fi

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Virtual environment not found. Creating one..."
    $PYTHON_CMD -m venv venv
    echo "Virtual environment created."
    echo ""
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Check if Python dependencies are installed
if ! python -c "import mido" 2>/dev/null; then
    echo "Installing Python dependencies..."
    pip install --upgrade pip
    pip install -r requirements.txt
    echo ""
    echo "Python dependencies installed successfully!"
    echo ""
fi

# Check if Node.js dependencies are installed
if [ -f "package.json" ] && command -v node &> /dev/null; then
    if [ ! -d "node_modules" ]; then
        echo "Installing Node.js dependencies..."
        npm install
        echo ""
        echo "Node.js dependencies installed successfully!"
        echo ""
    fi
fi

# Check if config file exists
if [ ! -f "config.json" ]; then
    echo "Error: config.json not found!"
    echo "Please make sure config.json is in the same directory as this script."
    echo ""
    read -p "Press Enter to exit..."
    exit 1
fi

echo "========================================="
echo "Starting MIDI Robots..."
echo "========================================="
echo ""
echo "Press Ctrl+C to stop the program"
echo ""

# Run the MIDI robots system (defaults loaded from config.json, control from Max)
python midi_robots.py --no-ml

# Keep terminal open if there's an error
if [ $? -ne 0 ]; then
    echo ""
    echo "An error occurred."
    read -p "Press Enter to exit..."
fi
