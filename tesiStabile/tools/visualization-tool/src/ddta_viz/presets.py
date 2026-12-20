"""Read declarative visualization presets, not editor state (VIS-SEL02)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ddta_engine.protocol import decode_json
from ddta_yaml import load_yaml
from yaml import YAMLError

from .contracts import validate
from .revisions import canonical_json


@dataclass(frozen=True)
class Preset:
    """An independent, validated configuration that callers may copy and edit."""

    _json: str

    def __post_init__(self) -> None:
        """Reject invalid variants of the serialized configuration envelope."""
        data = decode_json(self._json)
        validate("preset", data)
        object.__setattr__(self, "_json", canonical_json(data))

    @classmethod
    def from_text(cls, text: str) -> Preset:
        """Use the framework's strict YAML loader, then the contract schema."""
        data = load_yaml(text, key_policy="string", eager=True)
        validate("preset", data)
        return cls(canonical_json(data))

    @property
    def id(self) -> str:
        """Return the declared identifier; never infer it from a filename."""
        return self.to_dict()["id"]

    def to_dict(self) -> dict[str, Any]:
        """Return an editable copy, not state shared with other requests."""
        return decode_json(self._json)


def load_presets(directory: Path) -> tuple[Preset, ...]:
    """Discover explicit YAML files in a caller-selected configuration folder.

    Args:
        directory: External preset directory, provided by the integration.

    Returns:
        Valid preset snapshots sorted by identifier. Empty folder is valid.

    Raises:
        ValueError: Duplicate identifier, invalid YAML or preset contract.
        OSError: Directory or file cannot be read.

    Notes:
        No search of project documents, no built-in name-driven behavior and
        no silent file precedence. Persistence of user preferences is owned
        by the caller. The service itself only accepts a resolved view.
    """
    if not directory.is_dir():
        raise ValueError(f"Preset directory does not exist: {directory}")
    presets = {}
    for path in sorted(directory.iterdir()):
        if path.suffix.lower() not in (".yaml", ".yml") or not path.is_file():
            continue
        try:
            preset = Preset.from_text(path.read_text(encoding="utf-8-sig"))
        except (ValueError, TypeError, YAMLError) as exc:
            raise ValueError(f"{path.name}: {exc}") from exc
        if preset.id in presets:
            raise ValueError(f"Duplicate preset id: {preset.id}")
        presets[preset.id] = preset
    return tuple(presets[key] for key in sorted(presets))
