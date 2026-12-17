"""Immutable project document index and query API (DI-06–09, DI-12–15)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Mapping

from .document_models import DocumentRecord, MetadataBlock
from .schema_models import DocumentSchemaSnapshot, DocumentTypeSchema

RelationKind = Literal["parent", "dependsOn"]
SourceFailureKind = Literal["io", "decode"]
CategoryEvidence = Literal["declared", "filename", "directory", "any"]
ResolutionStatus = Literal[
    "resolved", "not-observed", "ambiguous", "non-effective",
]


@dataclass(frozen=True, slots=True)
class IdentifierOccurrence:
    """One written string ID in an individually readable metadata fence.

    Category and sequence key are observations of the normative patterns,
    not a judgment of document validity. Invalid IDs remain identifiable.
    """

    record: DocumentRecord
    block_index: int
    identifier: str
    document_type: DocumentTypeSchema | None
    sequence_key: str | None

    @property
    def block(self) -> MetadataBlock:
        """Return the original metadata evidence."""
        return self.record.metadata_blocks[self.block_index]

    @property
    def effective(self) -> bool:
        """Whether the record has a single usable metadata declaration."""
        return self.record.metadata is not None


@dataclass(frozen=True, slots=True)
class DocumentRelation:
    """One written reference, without resolving or validating its target.

    The exact source record, fence and optional zero-based list index
    identify occurrences, including repeated, self and dangling references.
    """

    source: DocumentRecord
    block_index: int
    kind: RelationKind
    target_id: str
    item_index: int | None = None

    @property
    def block(self) -> MetadataBlock:
        """Return the fence carrying the reference."""
        return self.source.metadata_blocks[self.block_index]

    @property
    def effective(self) -> bool:
        """Whether this reference belongs to a single usable declaration."""
        return self.source.metadata is not None


@dataclass(frozen=True, slots=True)
class DocumentSourceFailure:
    """An explicitly requested source which could not be acquired.

    No Markdown snapshot or classification is fabricated from failing I/O.
    """

    project_path: str
    kind: SourceFailureKind
    message: str


@dataclass(frozen=True, slots=True)
class IdentifierResolution:
    """Resolution evidence within the explicitly supplied source set.

    A resolved observation is not a validity judgment. Acquisition
    completeness concerns physical sources, not malformed metadata or
    whether the caller supplied every relevant file.
    """

    identifier: str
    occurrences: tuple[IdentifierOccurrence, ...]
    source_failures: tuple[DocumentSourceFailure, ...]

    @property
    def status(self) -> ResolutionStatus:
        """Classify all occurrences, without discarding competing evidence."""
        if not self.occurrences:
            return "not-observed"
        if len(self.occurrences) > 1:
            return "ambiguous"
        if not self.occurrences[0].effective:
            return "non-effective"
        return "resolved"

    @property
    def is_resolved(self) -> bool:
        """Whether one usable declaration was observed in this source set."""
        return self.status == "resolved"

    @property
    def document(self) -> DocumentRecord | None:
        """Return the sole usable record, never an arbitrarily chosen one."""
        return self.occurrences[0].record if self.is_resolved else None

    @property
    def acquisition_complete(self) -> bool:
        """Whether all explicitly supplied physical sources were acquired."""
        return not self.source_failures


def _matches_category(
    record: DocumentRecord, category: str, evidence: CategoryEvidence,
) -> bool:
    """Compare the requested category to the selected record observations."""
    observations = {
        "declared": record.declared_type,
        "filename": record.filename_type,
        "directory": record.directory_type,
    }
    contracts = (observations.values() if evidence == "any"
                 else (observations[evidence],))
    return any(contract is not None and contract.category == category
               for contract in contracts)


def _filter_relations(
    relations: tuple[DocumentRelation, ...], kind: RelationKind | None,
    effective_only: bool,
) -> tuple[DocumentRelation, ...]:
    """Filter stored relation evidence without changing order or identity."""
    if kind not in (None, "parent", "dependsOn"):
        raise ValueError(f"Unknown relation kind: {kind!r}")
    if kind is None and not effective_only:
        return relations
    return tuple(
        relation for relation in relations
        if (kind is None or relation.kind == kind)
        and (not effective_only or relation.effective)
    )


@dataclass(frozen=True, slots=True)
class DocumentIndex:
    """Indexed evidence from an explicitly bounded set of project sources.

    Records and failures are ordered by exact logical path. Index maps
    expose immutable occurrence tuples. Incoming references are keyed
    by written target ID, not resolved document, so ambiguity is visible.
    """

    schema: DocumentSchemaSnapshot
    documents: tuple[DocumentRecord, ...]
    by_path: Mapping[str, DocumentRecord]
    by_identifier: Mapping[str, tuple[IdentifierOccurrence, ...]]
    by_sequence: Mapping[tuple[str, str], tuple[IdentifierOccurrence, ...]]
    relations: tuple[DocumentRelation, ...]
    outgoing: Mapping[str, tuple[DocumentRelation, ...]]
    incoming: Mapping[str, tuple[DocumentRelation, ...]]
    excluded_paths: tuple[str, ...]
    source_failures: tuple[DocumentSourceFailure, ...]


    @property
    def acquisition_complete(self) -> bool:
        """Whether all explicitly supplied sources were acquired (DI-05)."""
        return not self.source_failures

    def find_documents(
        self, *, category: str | None = None,
        project_path: str | None = None,
        category_evidence: CategoryEvidence = "declared",
        project_document_name: bool | None = None,
    ) -> tuple[DocumentRecord, ...]:
        """Find candidates satisfying the requested observations.

        Args:
            category: Exact schema category, or no category filter.
            project_path: Exact logical path, or no path filter.
            category_evidence: Which category observation to consult;
                "any" checks the three record-level observations.
            project_document_name: Match the special-name flag when set.

        Returns:
            Matching records in original index order. Unknown exact
            category or path returns an empty tuple.

        Raises:
            ValueError: Unsupported category evidence selector.

        References:
            DI-02, DI-05, DI-12, DI-13.
        """
        if category_evidence not in (
            "declared", "filename", "directory", "any",
        ):
            raise ValueError(
                f"Unknown category evidence: {category_evidence!r}",
            )
        if project_path is None:
            records = self.documents
        else:
            record = self.by_path.get(project_path)
            records = () if record is None else (record,)
        return tuple(
            record for record in records
            if (category is None or _matches_category(
                record, category, category_evidence,
            ))
            and (project_document_name is None
                 or record.project_document_name == project_document_name)
        )

    def find_identifier_occurrences(
        self, identifier: str, *, effective_only: bool = False,
    ) -> tuple[IdentifierOccurrence, ...]:
        """Find exact written ID occurrences, retaining duplicates (DI-13).

        The optional filter selects a single usable declaration per record,
        not valid identities or a globally unique document.
        """
        occurrences = self.by_identifier.get(identifier, ())
        if not effective_only:
            return occurrences
        return tuple(item for item in occurrences if item.effective)

    def find_sequence_occurrences(
        self, category: str, sequence_key: str, *,
        effective_only: bool = False,
    ) -> tuple[IdentifierOccurrence, ...]:
        """Find an exact stored category/sequence group (DI-06, DI-13).

        The key is already declared and extracted during acquisition.
        This lookup does not parse IDs or generate new sequence keys.
        """
        occurrences = self.by_sequence.get((category, sequence_key), ())
        if not effective_only:
            return occurrences
        return tuple(item for item in occurrences if item.effective)

    def resolve_identifier(self, identifier: str) -> IdentifierResolution:
        """Resolve among all observed declarations without guessing (DI-14).

        A result also retains source failures. Consumers must distinguish
        "not-observed" from proven absence, and local uniqueness from
        uniqueness in a larger or incompletely acquired project.
        """
        return IdentifierResolution(
            identifier, self.find_identifier_occurrences(identifier),
            self.source_failures,
        )

    def find_outgoing(
        self, project_path: str, *, kind: RelationKind | None = None,
        effective_only: bool = False,
    ) -> tuple[DocumentRelation, ...]:
        """Find written references by exact source path (DI-07, DI-13).

        The optional filters select role and usable metadata evidence.
        No target resolution or inferred edge is performed.
        """
        return _filter_relations(
            self.outgoing.get(project_path, ()), kind, effective_only,
        )

    def find_incoming(
        self, identifier: str, *, kind: RelationKind | None = None,
        effective_only: bool = False,
    ) -> tuple[DocumentRelation, ...]:
        """Find written references to an exact target ID (DI-07, DI-13).

        The target need not be present or uniquely resolved. These are
        incoming declarations, not established graph links.
        """
        return _filter_relations(
            self.incoming.get(identifier, ()), kind, effective_only,
        )
