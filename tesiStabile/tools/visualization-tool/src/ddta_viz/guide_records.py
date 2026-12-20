"""Acquire normative graphics records with the existing DDTA parsers."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ddta_markdown import parse_file, SourceSpan
from ddta_yaml import load_yaml
from yaml import YAMLError


@dataclass(frozen=True)
class GuideRecord:
    """One parsed declaration and its original source interval.

    The caller owns the parsed mapping; immutable compiled snapshots are
    constructed later, rather than sharing this editable acquisition value.
    """

    source: Path
    span: SourceSpan
    value: dict[str, Any]


def read_guide_records(path: Path) -> tuple[GuideRecord, ...]:
    """Acquire top-level normative YAML blocks in document order.

    Args:
        path: Explicit local Markdown guide.

    Returns:
        Parsed records with physical source intervals; zero if the guide
        has no normative declarations.

    Raises:
        ValueError: Unclosed or malformed declaration.
        OSError: Unreadable guide.

    References:
        VIS-ARCH01, VIS-RULE01.
    """
    document = parse_file(path)
    records = []
    for block in document.find_fenced_blocks(
        info="yaml ddta-visualization", context=()
    ):
        location = f"{path} (offset {block.span.start})"
        if not block.closed:
            raise ValueError(f"{location}: unclosed graphical declaration")
        try:
            value = load_yaml(block.content, key_policy="string", eager=True)
        except (ValueError, YAMLError) as exc:
            raise ValueError(f"{location}: {exc}") from exc
        if not isinstance(value, dict) or any(
            not isinstance(value.get(key), str) or not value[key].strip()
            for key in ("record", "module")
        ):
            raise ValueError(f"{location}: record and module required")
        records.append(GuideRecord(path.resolve(), block.span, value))
    return tuple(records)
