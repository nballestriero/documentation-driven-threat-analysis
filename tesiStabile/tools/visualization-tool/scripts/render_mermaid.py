"""Avvio autonomo di render_mermaid da qualunque directory, senza PYTHONPATH."""
from pathlib import Path
import sys

# Resolve the shared services from the same stable distribution.
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "common"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ddta_viz.render_mermaid import main

if __name__ == "__main__":
    raise SystemExit(main())
