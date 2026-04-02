"""
conftest.py — root-level pytest configuration.
Ensures the src/ directory is on sys.path for all test modules.
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
