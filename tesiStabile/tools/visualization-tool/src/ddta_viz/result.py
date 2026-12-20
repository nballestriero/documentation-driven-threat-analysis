"""Assemble the explicit result envelope independently of service orchestration."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
from typing import Any

from .contracts import validate
from .graphic_model import GraphicModel


@dataclass(frozen=True)
class RenderedArtifact:
    """One textual representation, detached from renderer and source graph."""

    format: str
    media_type: str
    content: str

    def to_dict(self) -> dict[str, str]:
        """Publish the exact UTF-8 bytes' hash, not a file-based artifact."""
        return {
            "format": self.format, "mediaType": self.media_type,
            "content": self.content,
            "sha256": sha256(self.content.encode("utf-8")).hexdigest(),
        }


def make_result(*, request_id: str, revisions: dict[str, str | None],
                model: GraphicModel | None, artifact: RenderedArtifact | None,
                diagnostics: list[dict[str, Any]],
                statistics: dict[str, int]) -> dict[str, Any]:
    """Publish success with model/artefact, or error with no new diagram.

    Args:
        request_id: Opaque correlation token provided by the caller.
        revisions: Effective revisions resolved by the service.
        model: Validated graphical snapshot; None on failure.
        artifact: Rendered text in its declared format; None on failure.
        diagnostics: Normalized visualization diagnostics.
        statistics: Available counts, never inferred missing counts.

    Returns:
        An independent validated result envelope.

    Raises:
        ValueError: Inconsistent status, revisions or diagnostics.
    """
    if (model is None) != (artifact is None):
        raise ValueError("A successful result requires model and artifact together")
    success = model is not None
    if success and any(item["severity"] == "error" for item in diagnostics):
        raise ValueError("A failed visualization must not publish a new diagram")
    data = {
        "schema": "ddta-visualization-result-v3", "requestId": request_id,
        "status": "success" if success else "error", "revisions": deepcopy(revisions),
        "graphicModel": model.to_dict() if model is not None else None,
        "artifacts": [] if artifact is None else [artifact.to_dict()],
        "diagnostics": deepcopy(diagnostics), "statistics": dict(statistics),
    }
    validate_result(data)
    return data


def validate_result(data: dict[str, Any]) -> None:
    """Check result invariants and exact UTF-8 artifact hashes at the boundary."""
    validate("result", data)
    if data["status"] == "success":
        model = GraphicModel.from_dict(data["graphicModel"])
        if not model.to_dict()["iriReferencesResolved"]:
            raise ValueError("Unresolved IRI references in a published result")
        if any(item["severity"] == "error" for item in data["diagnostics"]):
            raise ValueError("A successful visualization cannot contain errors")
        if len(data["artifacts"]) != 1:
            raise ValueError("Exactly one textual artifact is supported")
        for artifact in data["artifacts"]:
            actual = sha256(artifact["content"].encode("utf-8")).hexdigest()
            if actual != artifact["sha256"]:
                raise ValueError("Visualization artifact content hash mismatch")
