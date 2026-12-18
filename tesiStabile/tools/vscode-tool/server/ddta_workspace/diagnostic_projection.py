"""Language Server projection of classified documentary evidence."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from pathlib import Path
from typing import Any, Iterable, Mapping

from .documentation_workspace import DocumentationSnapshot
from .positions import position


def lsp_severity(severity: str) -> int:
    """Translate a classified severity to LSP without changing its meaning."""
    return {"error": 1, "warning": 2, "information": 3, "hint": 4}[severity]


def project_document_findings(
    captured: DocumentationSnapshot, project_root: Path,
    source: str, findings: Iterable[dict[str, Any]],
    open_uris: Mapping[Path, str],
) -> tuple[dict[Path, list[dict]], list[dict]]:
    """Locate only original evidence on the acquired document revisions.

    Args:
        captured: Shared index and source snapshot used for validation.
        project_root: Physical root used to name project-relative sources.
        source: LSP diagnostic source label.
        findings: Classified, caller-owned domain findings.
        open_uris: Client URI aliases for open buffers.
    Returns:
        Diagnostics grouped by physical path, and findings without primary
        locations. The latter must remain visible as project-level evidence.
    Notes:
        Structural evidence has no role and all observed locations are
        primary. Relational references are primary and targets related only.
        Deduplicate only locations within one finding, never different rules
        or logical reference occurrences. No fictitious URI is published.
    """
    sources = {
        doc.path.relative_to(project_root).as_posix(): doc
        for doc in captured.workspace.documents if doc.role == "model"
    }
    grouped: dict[Path, list[dict]] = defaultdict(list)
    unlocated = []
    for finding in findings:
        locations = {}
        primary = set()
        for evidence in finding["evidence"]:
            logical = evidence["projectPath"]
            doc = sources.get(logical)
            record = captured.index.by_path.get(logical)
            if (doc is None or record is None
                    or evidence["sourceId"] is None
                    or evidence["sourceId"] != record.document.source_id
                    or record.document.source != doc.text):
                continue
            span = evidence["span"]
            if span is None:
                start = end = 0
            else:
                start, end = span["start"], span["end"]
                if not 0 <= start <= end <= len(doc.text):
                    continue
            key = (doc.path, start, end)
            is_primary = evidence.get("role") in (None, "reference")
            # Prefer a primary role, then exact coordinates over an anchor.
            previous = locations.get(key)
            if (previous is None or
                    (is_primary and key not in primary) or
                    (is_primary == (key in primary)
                     and previous[2] and span is not None)):
                locations[key] = (
                    {"uri": open_uris.get(doc.path, doc.path.as_uri()),
                     "range": {"start": position(doc.text, start),
                               "end": position(doc.text, end)}},
                    evidence.get("role"), span is None,
                )
            if is_primary:
                primary.add(key)
        if not primary:
            unlocated.append(deepcopy(finding))
            continue
        for key, (location, _, document_level) in locations.items():
            if key not in primary:
                continue
            message = finding["message"]
            if document_level:
                message = "[Document-level] " + message
            if finding.get("configurationError"):
                message += " " + finding["configurationError"]["message"]
            related = [
                {"location": other, "message": {
                    "target": "Referenced declaration",
                    "excluded-target": "Excluded target declaration",
                    "reference": "Related reference",
                }.get(role, "Related evidence")}
                for other_key, (other, role, _) in locations.items()
                if other_key != key
            ]
            grouped[key[0]].append({
                "range": location["range"], "severity": lsp_severity(
                    finding["severity"]),
                "source": source, "code": finding["code"],
                "message": message, "data": deepcopy(finding),
                "relatedInformation": related,
            })
    return dict(grouped), unlocated
