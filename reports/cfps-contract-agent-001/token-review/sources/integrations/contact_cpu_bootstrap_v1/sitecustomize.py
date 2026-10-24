"""Explicit native-package bootstrap for a separate GCC CPython diagnostic.

This does not change either installed virtual environment or the existing CPU
bootstrap. The diagnostic pins this file and the actual resolved package paths.
"""
from pathlib import Path
import site

_root = Path(__file__).resolve().parents[2]
site.addsitedir(str(_root / 'vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages'))
