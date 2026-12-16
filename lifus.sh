#!/bin/bash
# Lifus launcher - runs as regular user, uses pkexec for disk operations

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/venv"

# Check if venv exists
if [ ! -d "$VENV_DIR" ]; then
    echo "Virtual environment not found. Creating..."
    python3 -m venv "$VENV_DIR"
    source "$VENV_DIR/bin/activate"
    pip install -r "$SCRIPT_DIR/requirements.txt"
else
    source "$VENV_DIR/bin/activate"
fi

# Check if pkexec is available
if ! command -v pkexec &> /dev/null; then
    echo "Warning: pkexec not found. Some operations may require sudo."
    echo "Install polkit for better privilege management."
fi

# Run Lifus (no sudo needed)
python3 "$SCRIPT_DIR/run.py"
