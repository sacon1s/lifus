#!/bin/bash
# Lifus installer script

set -e

echo "Installing Lifus..."

# Check for Python 3
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not installed."
    exit 1
fi

# Check for pip
if ! command -v pip3 &> /dev/null; then
    echo "Error: pip3 is required but not installed."
    exit 1
fi

# Install dependencies
echo "Installing Python dependencies..."
pip3 install -r requirements.txt

# Install Lifus
echo "Installing Lifus package..."
pip3 install .

echo ""
echo "✓ Lifus installed successfully!"
echo ""
echo "To run Lifus:"
echo "  lifus"
echo ""
echo "Or run directly from source:"
echo "  python3 run.py"
echo ""
echo "Note: You need root privileges to write to USB devices:"
echo "  sudo lifus"
echo ""
