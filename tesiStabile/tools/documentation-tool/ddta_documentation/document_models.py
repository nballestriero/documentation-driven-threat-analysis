"""Immutable observations of one project document (DI-01–06, DI-08–10)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Mapping

from ddta_markdown import FencedBlock, ListItem, MarkdownDocument

from .schema_models import DocumentTypeSchema

MetadataProblemKind = Literal["yaml", "root-type", "unsupported-value"]


@dataclass(frozen=True, slots=True)
class MetadataProblem:
    """Describe an acquisition problem, not a classified diagnostic.

    The containing MetadataBlock identifies the original fence. The
    message can contain parser coordinates relative to its YAML content.
    """

    kind: MetadataProblemKind
    message: str


@dataclass(frozen=True, slots=True)
class MetadataBlock:
    """One metadata fence and its independently acquired mapping, if any.

    Values are recursively immutable. Unclosed and nested fences retain
    their structural evidence but are not interpreted as declarations.
    """

    fence: FencedBlock
    values: Mapping[str, object] | None = None
    problem: MetadataProblem | None = None


@dataclass(frozen=True, slots=True)
class DocumentRecord:
    """Observations from a single Markdown revision, valid or otherwise.

    The three category observations are independent. None means that
    particular observation cannot resolve a category, not that the
    document is valid or invalid. The project path is caller-supplied;
    the Markdown snapshot carries the original source identity.
    """

    project_path: str
    document: MarkdownDocument
    metadata_blocks: tuple[MetadataBlock, ...]
    declared_type: DocumentTypeSchema | None
    filename_type: DocumentTypeSchema | None
    directory_type: DocumentTypeSchema | None
    project_document_name: bool

    @property
    def metadata(self) -> Mapping[str, object] | None:
        """Return the mapping only when exactly one fence is available.

        No first/last-wins policy is applied to duplicate declarations.
        """
        if len(self.metadata_blocks) != 1:
            return None
        return self.metadata_blocks[0].values

    @property
    def identifier(self) -> str | None:
        """Return the written string identity without repairing it."""
        metadata = self.metadata
        value = metadata.get("id") if metadata is not None else None
        return value if isinstance(value, str) else None

    @property
    def turtle_blocks(self) -> tuple[FencedBlock, ...]:
        """Return Turtle-language fences, including incomplete ones.

        Exact info strings, original context and closure are retained
        for subsequent consumers; RDF is not interpreted here.
        """
        return self.document.find_fenced_blocks(language="turtle")

    @property
    def verification_items(self) -> tuple[ListItem, ...]:
        """Return list evidence in declared top-level verification sections.

        Repeated sections and nested items remain visible. Identification
        of valid verification conditions belongs to structural validation.
        """
        contract = self.declared_type
        if contract is None or contract.verification is None:
            return ()
        sections = self.document.find_sections(
            title=contract.verification.section, level=2, context=(),
        )
        return tuple(
            item
            for section in sections
            for item in self.document.find_list_items(section=section)
        )
