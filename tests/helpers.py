"""Shared test setup: headless ursina stand-in and the project on sys.path."""
import os
import sys

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(TESTS_DIR)
FAKE_URSINA_DIR = os.path.join(TESTS_DIR, "fake_ursina")

# The tests never open a window: use the stand-in for the ursina API.
for path in (FAKE_URSINA_DIR, PROJECT_DIR):
    if path not in sys.path:
        sys.path.insert(0, path)
