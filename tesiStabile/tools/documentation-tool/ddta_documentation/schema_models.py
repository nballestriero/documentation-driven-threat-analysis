"""Immutable document schema representations (DS-04–07, DS-11–14)."""
from __future__ import annotations

from dataclasses import dataclass
from re import Pattern
from typing import Literal, Mapping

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


NatureMode = Literal["fixed", "identityGroup", "inheritParent"]


@dataclass(frozen=True, slots=True)
class NatureSchema:
    """One declarative strategy for deriving ordinary document nature.

    A fixed rule uses value; identityGroup uses group and values.
    Inheritance has no local value and is evaluated on resolved parents.
    The loader enforces the mutually exclusive rule shapes.
    """

    mode: NatureMode
    value: str | None = None
    group: str | None = None
    values: Mapping[str, str] | None = None


@dataclass(frozen=True, slots=True)
class PerspectiveSchema:
    """Presentation policy over the declared nature domain.

    None in primary_natures denotes the explicit YAML scalar all.
    include_unresolved retains uncertain candidates without claiming nature.
    """

    primary_natures: tuple[str, ...] | None
    ancestor_context: bool
    include_unresolved: bool
    origin: SchemaOrigin


@dataclass(frozen=True, slots=True)
class CommonSchema:
    """Common field definitions, prior to category specialization."""

    version: int
    metadata: Mapping[str, MetadataField]
    additional_metadata: bool
    natures: tuple[str, ...]
    perspectives: Mapping[str, PerspectiveSchema]
    origin: SchemaOrigin


@dataclass(frozen=True, slots=True)
class IdentityGenerationSchema:
    """Finite, explicitly declared identifier construction domain (DS-15)."""

    template: str
    first: int
    last: int
    width: int
    variants: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class GeneratedIdentity:
    """One admissible identifier and its optional variant."""

    identifier: str
    variant: str | None


@dataclass(frozen=True, slots=True)
class IdentityGenerationGroup:
    """One ordinal with a shared uniqueness key and its alternatives."""

    number: int
    sequence_key: str
    identifiers: tuple[GeneratedIdentity, ...]


@dataclass(frozen=True, slots=True)
class IdentitySchema:
    """Identity validation, physical layout and optional construction rules."""

    pattern: Pattern[str]
    filename: str
    directory: str
    sequence_key_pattern: Pattern[str] | None
    origin: SchemaOrigin
    generation: IdentityGenerationSchema | None = None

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
    nature: NatureSchema

    def local_nature(self, identifier: str) -> str | None:
        """Interpret the local nature rule for a valid declared identifier.

        Args:
            identifier: Complete identifier matching this category.

        Returns:
            Declared nature for a fixed or identityGroup rule. None means
            the rule explicitly requires the resolved parent, not a default.

        Raises:
            ValueError: Identifier does not match the category.
            DocumentSchemaError: A valid ID supplies no mapped group value.

        References:
            DS-11–13.
        """
        match = self.identity.pattern.fullmatch(identifier)
        if match is None:
            raise ValueError(f"Invalid identifier: {identifier!r}")
        rule = self.nature
        if rule.mode == "inheritParent":
            return None
        if rule.mode == "fixed":
            assert rule.value is not None
            return rule.value

        # The loader has already verified that the named group exists.
        assert rule.group is not None and rule.values is not None
        captured = match.group(rule.group)
        if not captured or captured not in rule.values:
            raise DocumentSchemaError(
                f"No declared nature for {identifier!r}",
                self.origin, "nature.values",
            )
        return rule.values[captured]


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
