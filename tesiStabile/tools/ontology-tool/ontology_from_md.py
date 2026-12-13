#!/usr/bin/env python3
"""Portable entry point for the reusable :mod:`ddta_ontology` package."""
from pathlib import Path
import sys

# Resolve the shared library relative to this standalone launcher.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from ddta_ontology.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
