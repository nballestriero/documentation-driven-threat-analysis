"""Immutable generated document drafts and input errors (DG-08–15)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .document_models import DocumentRecord
from .metadata_rules import MetadataViolation
from .schema_models import DocumentSchemaSnapshot


class DocumentGenerationError(ValueError):
    """Reject an invalid or unrepresentable draft request."""

    def __init__(
        self, code: str, field: str, message: str, *,
        violations: tuple[MetadataViolation, ...] = (),
    ) -> None:
        """Preserve the input field and available constraint facts."""
        self.code = code
        self.field = field
        self.violations = violations
        super().__init__(f"{field}: {message}")


@dataclass(frozen=True, slots=True)
class DocumentDraft:
    """Generated Markdown and its acquisition, without a physical file.

    A draft contains a skeleton, not a completed or validated specification.
    The immutable record retains the exact generated source and positions.
    """

    schema: DocumentSchemaSnapshot
    record: DocumentRecord

    @property
    def project_path(self) -> str:
        """Return the proposed path relative to the project root."""
        return self.record.project_path

    @property
    def markdown(self) -> str:
        """Return the exact generated Markdown source (LF line endings)."""
        return self.record.document.source

    @property
    def category(self) -> str | None:
        """Return the ordinary category, absent for Project Framing."""
        contract = self.record.declared_type
        return contract.category if contract is not None else None

    @property
    def identifier(self) -> str | None:
        """Return the explicit ID, absent for Project Framing."""
        return self.record.identifier

    @property
    def metadata(self) -> Mapping[str, object] | None:
        """Return acquired immutable metadata, if allowed by the contract."""
        return self.record.metadata
