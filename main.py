"""Oppstartspunkt for Prefiksfri Supernode-komprimering (Tkinter GUI)."""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.app import run_app


if __name__ == "__main__":
    run_app()
