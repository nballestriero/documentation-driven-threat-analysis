"""Immutable document schema representations (DS-04–07)."""
from __future__ import annotations

from dataclasses import dataclass
from re import Pattern
from typing import Mapping

from ddta_markdown import MarkdownDocument, SourceSpan


@dataclass(frozen=True, slots=True)
class SchemaOrigin:
    """Locate a normative declaration in its original Markdown revision."""

    source_id: str | None
    span: SourceSpan


class DocumentSchemaError(ValueError):
    """Report an invalid or unsupported normative contract."""

    def __init__(
        self, message: str, origin: SchemaOrigin, field: str, *,
        related_origins: tuple[SchemaOrigin, ...] = (),
    ) -> None:
        """Preserve evidence without inventing property-level coordinates.

        Args:
            message: Description of the violated constraint.
            origin: Source block, or entire document for a missing record.
            field: Logical path of the offending declaration.
            related_origins: Additional declarations involved in the error.
        """
        self.origin = origin
        self.field = field
        self.related_origins = related_origins
        super().__init__(f'{field}: {message}')


@dataclass(frozen=True, slots=True)
class MetadataField:
    """Describe a supported field and its constraints.

    ``required`` is None only for the parent role in the common contract;
    every effective category field has an explicit boolean requirement.
    """

    type: str
    required: bool | None
    allowed_values: tuple[str, ...] | None = None
    unique_items: bool | None = None


@dataclass(frozen=True, slots=True)
class CommonSchema:
    """Common field definitions, prior to category specialization."""

    version: int
    metadata: Mapping[str, MetadataField]
    additional_metadata: bool
    origin: SchemaOrigin


@dataclass(frozen=True, slots=True)
class IdentitySchema:
    """Identity validation and physical location rules, not ID generation."""

    pattern: Pattern[str]
    filename: str
    directory: str
    sequence_key_pattern: Pattern[str] | None
    origin: SchemaOrigin

    def matches(self, identifier: str) -> bool:
        """Return whether the entire identifier matches the pattern."""
        return self.pattern.fullmatch(identifier) is not None

    def sequence_key(self, identifier: str) -> str:
        """Extract the declared uniqueness key for a valid identifier.

        Args:
            identifier: Candidate document identity.

        Returns:
            Declared sequence key, or the identity itself if none is declared.

        Raises:
            ValueError: Identifier does not satisfy the identity pattern.
            DocumentSchemaError: Valid identifier has no usable sequence key.
        """
        if not self.matches(identifier):
            raise ValueError(f"Invalid identifier: {identifier!r}")
        if self.sequence_key_pattern is None:
            return identifier
        match = self.sequence_key_pattern.fullmatch(identifier)
        if match is None or not match.group(1):
            raise DocumentSchemaError(
                f'No declared sequence key for {identifier!r}',
                self.origin, 'identity.sequenceKeyPattern',
            )
        return match.group(1)


@dataclass(frozen=True, slots=True)
class ParentSchema:
    """Allowed parent relation and target categories."""

    allowed: bool
    required: bool
    categories: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SectionsSchema:
    """Methodological section contract, preserving declaration order."""

    required: tuple[str, ...]
    optional: tuple[str, ...]
    additional_sections: bool


@dataclass(frozen=True, slots=True)
class OntologySchema:
    """Whether Turtle declarations are allowed or required."""

    allowed: bool
    required: bool


@dataclass(frozen=True, slots=True)
class VerificationSchema:
    """Constraints on the local verification identifiers and references."""

    section: str
    identifier_pattern: Pattern[str]
    min_items: int
    unique_identifiers: bool
    reference_format: str


@dataclass(frozen=True, slots=True)
class DocumentTypeSchema:
    """Effective contract: inherited metadata is resolved at acquisition."""

    category: str
    identity: IdentitySchema
    metadata: Mapping[str, MetadataField]
    additional_metadata: bool
    parent: ParentSchema
    sections: SectionsSchema
    ontology: OntologySchema
    verification: VerificationSchema | None
    origin: SchemaOrigin
    common_origin: SchemaOrigin


@dataclass(frozen=True, slots=True)
class ProjectDocumentSchema:
    """Contract for the special fixed-name project-root document."""

    filename: str
    location: str
    min_count: int
    max_count: int
    metadata_allowed: bool
    sections: SectionsSchema
    ontology: OntologySchema
    origin: SchemaOrigin


@dataclass(frozen=True, slots=True)
class DocumentSchemaSnapshot:
    """Verified contracts from one source revision (DS-07, DS-08)."""

    document: MarkdownDocument
    common: CommonSchema
    categories: Mapping[str, DocumentTypeSchema]
    project_document: ProjectDocumentSchema

    @property
    def version(self) -> int:
        """Return the supported language version."""
        return self.common.version

    def category_for_id(self, identifier: str) -> DocumentTypeSchema | None:
        """Resolve an identifier without arbitrarily choosing an overlap.

        Args:
            identifier: Identity to resolve using the declared patterns.

        Returns:
            Matching category contract, or None when no pattern matches.

        Raises:
            DocumentSchemaError: More than one category matches the identifier.
        """
        matches = [item for item in self.categories.values()
                   if item.identity.matches(identifier)]
        if len(matches) > 1:
            categories = ', '.join(item.category for item in matches)
            raise DocumentSchemaError(
                f'Ambiguous identifier {identifier!r}: {categories}',
                matches[0].origin, 'identity.pattern',
                related_origins=tuple(item.origin for item in matches[1:]),
            )
        return matches[0] if matches else None
