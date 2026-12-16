#!/usr/bin/env python3
"""
Quick launcher for Lifus without installation.
Run this script to start Lifus directly from source.
Runs as regular user, uses pkexec for disk operations.
"""

import sys
import os

# Add project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from lifus.main import main

if __name__ == "__main__":
    main()
