"""Explicit, non-overwriting publication of a confirmed documentary draft."""
from __future__ import annotations

from fnmatch import fnmatch
from functools import lru_cache
import os
from pathlib import Path, PurePosixPath
import tempfile

from .documentation_authoring import DocumentationAuthoring
from .workspace import ProjectConfig, Snapshot


def _matches_file(relative: Path, pattern: str) -> bool:
    """Match a prospective file against an anchored project glob.

    Path.glob cannot discover a file before it exists. Match path segments
    using the platform's filename matching and recursive directory glob.
    Directory-only selectors (including terminal **, whose semantics differ
    across Python versions) are not sufficient for safe authoring.
    """
    separators = tuple(s for s in (os.sep, os.altsep) if s)
    parts = Path(pattern).parts
    if not parts or pattern.endswith(separators) or parts[-1] == "**":
        return False

    @lru_cache(maxsize=None)
    def matches(i: int, j: int) -> bool:
        if j == len(parts):
            return i == len(relative.parts)
        if parts[j] == "**":
            return (matches(i, j + 1)
                    or (i < len(relative.parts) - 1 and matches(i + 1, j)))
        return (i < len(relative.parts) and fnmatch(relative.parts[i], parts[j])
                and matches(i + 1, j + 1))

    return matches(0, 0)


def _destination(config: ProjectConfig, project_path: str) -> Path:
    """Check that the proposed path is a new, selected model Markdown file."""
    logical = PurePosixPath(project_path)
    if (logical.is_absolute() or ".." in logical.parts
            or logical.suffix != ".md" or not logical.parts):
        raise ValueError("Invalid generated Markdown path.")
    relative = Path(*logical.parts)
    destination = config.root / relative
    if not any(_matches_file(relative, p) for p in config.model_patterns):
        raise ValueError("Generated path is not selected by model; configure project and reopen.")
    if any(_matches_file(relative, p) for p in config.knowledge_patterns):
        raise ValueError("Generated path is also selected as knowledge.")
    if destination in {
        source for collection in (config.shape_sources, config.pattern_sources,
                                  config.ontology_modules)
        for _, source in collection
    }:
        raise ValueError("Generated path is reserved for normative sources.")

    # Reject redirected ancestors and case aliases even on case-sensitive
    # systems: a project should remain portable to Windows.
    current = config.root
    for part in relative.parts:
        if current.is_dir():
            aliases = [entry.name for entry in current.iterdir()
                       if entry.name.casefold() == part.casefold()]
            if any(name != part for name in aliases):
                raise ValueError("Generated path has a filesystem case alias.")
        current = current / part
        if (current.is_symlink() or getattr(current, "is_junction", lambda: False)()
                or current.resolve() != current):
            raise ValueError("Generated path traverses a redirected filesystem entry.")
        if current != destination and current.exists() and not current.is_dir():
            raise ValueError("Generated path parent is not a directory.")
    if destination.exists():
        raise FileExistsError(f"Document already exists: {project_path}")
    return destination


def _write_new(destination: Path, text: str) -> None:
    """Publish complete UTF-8 bytes atomically, never replacing an entry.

    A sibling temporary file and a hard link avoid partial publication and
    enforce exclusive destination creation. Unsupported filesystems fail
    closed rather than falling back to replacement.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(
        prefix=".ddta-draft-", suffix=".tmp", dir=destination.parent,
    )
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(text.encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


class DocumentCreation:
    """Regenerate and publish only an explicitly confirmed, current draft."""

    def __init__(self, authoring: DocumentationAuthoring) -> None:
        self.authoring = authoring
        self.config = authoring.workspace.config

    def create(self, snapshot: Snapshot, params: dict) -> dict:
        """Verify exact preview, scope acknowledgement and safe destination.

        The preview text is never trusted as writable content: the existing
        native generator supplies the final bytes. This method does not
        mutate the shared index; its coordinator refreshes after success.
        """
        if (set(params) != {"request", "preview", "confirmPartial"}
                or not isinstance(params["request"], dict)
                or not isinstance(params["preview"], dict)
                or type(params["confirmPartial"]) is not bool):
            raise ValueError("Expected explicit confirmed document draft.")
        actual = self.authoring.draft(snapshot, params["request"])
        if params["preview"] != {
            "projectPath": actual["projectPath"], "markdown": actual["markdown"],
        }:
            raise ValueError("Confirmed preview does not match the current generated document.")
        if actual["scope"] == "partial" and not params["confirmPartial"]:
            raise ValueError("Partial scope requires explicit confirmation.")
        destination = _destination(self.config, actual["projectPath"])
        _write_new(destination, actual["markdown"])
        return {
            "projectPath": actual["projectPath"], "uri": destination.as_uri(),
            "identifier": actual["identifier"],
        }
