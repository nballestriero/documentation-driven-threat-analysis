"""Run independent documentary validators over a shared captured revision."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from .diagnostic_projection import lsp_severity, project_document_findings
from .documentation_workspace import (
    DocumentationSnapshot, DocumentationWorkspace,
)
from .workspace import Snapshot


@dataclass(frozen=True)
class _Evaluation:
    """Private cached evaluation of one validator and its policy revision."""

    capture: DocumentationSnapshot
    inputs: tuple[bytes, bytes]
    findings: tuple[dict, ...]
    status: str
    complete: bool


class DocumentationDiagnostics:
    """Coordinate validation and LSP projection, not recognition or policy.

    Run on the single-writer Language Server coordinator. Repeated
    publications for the same source/schema/policy revision reuse
    independent results; every projection creates detached LSP dictionaries.
    """

    def __init__(self, workspace: DocumentationWorkspace) -> None:
        self.workspace = workspace
        self.policy_root = (workspace.config.framework_root
                            / "tools/documentation-tool/diagnostics")
        self._cache: dict[str, _Evaluation] = {}

    def _evaluate(self, name: str, captured: DocumentationSnapshot) -> _Evaluation:
        """Load the selected existing catalog/policy and delegate a pass."""
        from ddta_diagnostics import load_catalog, load_policy
        from ddta_documentation import (
            classify_relation_findings, classify_structure_findings,
            validate_project_relations, validate_project_structure,
        )
        from ddta_yaml import load_yaml

        # Independent policy and validator for each pass; never fall back
        # to another policy or the last successful evaluation after failure.
        if name == "structure":
            prefix = ""
            validate = validate_project_structure
            classify = classify_structure_findings
        else:
            prefix = "relations-"
            validate = validate_project_relations
            classify = classify_relation_findings
        inputs = (
            (self.policy_root / f"{prefix}catalog.yaml").read_bytes(),
            (self.policy_root / f"{prefix}default-policy.yaml").read_bytes(),
        )
        previous = self._cache.get(name)
        if (previous is not None and previous.capture is captured
                and previous.inputs == inputs):
            return previous
        catalog, policy = (load_yaml(data) for data in inputs)
        if not isinstance(catalog, dict) or not isinstance(policy, dict):
            raise ValueError(f"Expected YAML mappings for {name} policy and catalog")
        classified_policy = load_policy(policy, catalog=load_catalog(catalog))
        result = validate(captured.index, scope=captured.scope)
        evaluated = _Evaluation(
            captured, inputs, classify(result.findings, classified_policy),
            result.status, result.complete,
        )
        self._cache[name] = evaluated
        return evaluated

    def collect(
        self, snapshot: Snapshot, open_uris: Mapping[Path, str],
    ) -> tuple[dict[Path, list[dict]], dict[str, Any]]:
        """Return publication and status for exactly the requested revision.

        Unlocated findings and independent pass failures are exposed in
        status rather than attached to unrelated files. A failed pass does
        not suppress its peer or existing semantic engines.
        """
        try:
            captured = self.workspace.capture(snapshot)
        except Exception as exc:  # isolate acquisition failures from RDF engines
            self._cache.clear()
            return {}, {"enabled": True, "status": "unavailable",
                        "revision": snapshot.revision, "error": str(exc)}
        if captured is None:
            self._cache.clear()
            return {}, {"enabled": False, "status": "disabled",
                        "revision": snapshot.revision}

        summary = self.workspace.describe(captured)
        grouped: dict[Path, list[dict]] = defaultdict(list)
        passes = {}
        for name in ("structure", "relations"):
            try:
                result = self._evaluate(name, captured)
                located, unlocated = project_document_findings(
                    captured, self.workspace.config.root,
                    "DDTA " + name, result.findings, open_uris,
                )
                for path, items in located.items():
                    grouped[path].extend(items)
                passes[name] = {
                    "status": "evaluated", "complete": result.complete,
                    "outcome": result.status, "findings": len(result.findings),
                    "unlocatedFindings": unlocated,
                }
            except Exception as exc:
                # The adapter is the isolation boundary, as for independent
                # worker failures. Unexpected exceptions are also surfaced.
                self._cache.pop(name, None)
                passes[name] = {"status": "unavailable", "error": str(exc)}
        summary["validation"] = passes
        return dict(grouped), summary


def publication_messages(status: dict) -> tuple[tuple[int, str], ...]:
    """Expose project-level evidence and failures without invented locations."""
    messages = []
    if status["status"] == "unavailable":
        messages.append((1, "DDTA documentation unavailable: " + status["error"]))
    for name, result in status.get("validation", {}).items():
        if result["status"] == "unavailable":
            messages.append((1, f"DDTA {name} unavailable: {result['error']}"))
            continue
        for finding in result["unlocatedFindings"]:
            message = (f"DDTA {name} [{finding['code']}] "
                       f"{finding['message']}")
            if finding.get("configurationError"):
                message += " " + finding["configurationError"]["message"]
            messages.append((lsp_severity(finding["severity"]),
                             message))
    return tuple(messages)
