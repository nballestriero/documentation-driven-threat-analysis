"""Import the current framework through an isolated test distribution."""
from __future__ import annotations

import atexit
from functools import lru_cache
from pathlib import Path
import tempfile

from prepare import copy_framework


@lru_cache(maxsize=1)
def candidate_import_paths() -> tuple[str, ...]:
    """Copy one isolated current distribution per integration test process.

    Returns:
        Explicit import roots for the current engines and common
        services. The temporary directory is removed at process exit.

    References:
        SW-REPO-01, INT-API-05; DDTA_SOFTWARE_DEVELOPMENT.md §4.
    """
    directory = tempfile.TemporaryDirectory(prefix="ddta-test-imports-")
    atexit.register(directory.cleanup)
    framework = Path(directory.name) / "tesiStabile"
    copy_framework(framework)
    tools = framework / "tools"
    return tuple(str(tools / name) for name in (
        "common", "security-tool", "ontology-tool", "diagnostic-tool",
        "pattern-tool", "shacl-tool", "vocabulary-tool",
    ))
