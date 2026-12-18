"""Suggest identifiers from a qualified domain and the shared index."""
from __future__ import annotations

from pathlib import PurePosixPath

from .identifier_models import (
    IdentifierOccupancy, IdentifierProposal, IdentifierSuggestion,
    SuggestionScope, SuggestionStatus,
)
from .index_models import DocumentIndex
from .schema import generation_domain
from .schema_models import DocumentTypeSchema, IdentityGenerationGroup


def _occupancy(
    index: DocumentIndex, contract: DocumentTypeSchema,
    groups: tuple[IdentityGenerationGroup, ...],
) -> tuple[IdentifierOccupancy, ...]:
    """Collect written IDs and filenames without reacquiring any sources.

    The stored category/sequence keys are authoritative for written IDs.
    Case aliases of generated IDs are conservative occupancy evidence, not
    a change to the case-sensitive recognition rules.
    """
    by_key = {group.sequence_key: group for group in groups}
    by_alias = {
        identity.identifier.casefold(): group
        for group in groups for identity in group.identifiers
    }
    observations: list[IdentifierOccupancy] = []
    for (category, key), occurrences in index.by_sequence.items():
        if category != contract.category:
            continue
        group = by_key.get(key)
        observations.extend(
            IdentifierOccupancy(
                item.record.project_path, item.identifier, key,
                group.number if group is not None else None,
                "metadata", item,
            )
            for item in occurrences
        )

    for identifier, occurrences in index.by_identifier.items():
        group = by_alias.get(identifier.casefold())
        if group is None:
            continue
        observations.extend(
            IdentifierOccupancy(
                item.record.project_path, identifier, group.sequence_key,
                group.number, "metadata", item, case_alias=True,
            )
            for item in occurrences
            if (item.document_type is not contract
                or item.sequence_key != group.sequence_key)
        )

    # Excluded Markdown sources can still have a case-aliased filename.
    # A misplaced but recognizable filename also occupies its ordinal.
    for path in (*index.by_path, *index.excluded_paths):
        filename = PurePosixPath(path).name
        if not filename.lower().endswith(".md"):
            continue
        identifier = filename[:-3]
        record = index.by_path.get(path)
        exact = record is not None and record.filename_type is contract
        key = None
        if exact:
            key = contract.identity.sequence_key(identifier)
            group = by_key.get(key)
            observations.append(IdentifierOccupancy(
                path, identifier, key,
                group.number if group is not None else None, "filename",
            ))
        alias = by_alias.get(identifier.casefold())
        if alias is not None and alias.sequence_key != key:
            observations.append(IdentifierOccupancy(
                path, identifier, alias.sequence_key, alias.number,
                "filename", case_alias=True,
            ))
    return tuple(sorted(
        observations, key=lambda item: (
            item.project_path, item.kind, item.identifier, item.sequence_key,
            item.occurrence.block_index if item.occurrence else -1,
        ),
    ))


def suggest_identifiers(
    index: DocumentIndex, category: str, *, scope: SuggestionScope,
    variant: str | None = None,
) -> IdentifierSuggestion:
    """Propose the next ordinal without assigning it or filling old gaps.

    Args:
        index: Shared project index for the current source revision.
        category: Exact declared ordinary category.
        scope: Caller assertion of complete or partial project coverage.
        variant: Optional declared alternative. None exposes all alternatives
            of the same next ordinal, not independent available numbers.

    Returns:
        Immutable proposals or an explicit blocking state with observations.
        Incoming written references to each proposed ID remain visible.

    Raises:
        KeyError: Unknown ordinary category.
        ValueError: Unsupported scope or variant.
        DocumentSchemaError: Incoherent normative generation domain.

    Notes:
        No validation, new parse, filesystem access, reservation or write.
        A proposal is not proof of physical path availability or future
        uniqueness. The consumer must recheck the current revision before
        writing; an explicit user choice is still required.

    References:
        DG-01–07, DS-15–16, DI-06, DI-13.
    """
    if scope not in ("complete", "partial"):
        raise ValueError(f"Unknown project scope: {scope!r}")
    contract = index.schema.categories[category]
    rule = contract.identity.generation
    if variant is not None and (rule is None or variant not in rule.variants):
        raise ValueError(f"Unknown variant for {category!r}: {variant!r}")
    groups = generation_domain(index.schema, category)
    if not groups:
        return IdentifierSuggestion(
            index, category, variant, scope, "manual-only",
        )

    occupancy = _occupancy(index, contract, groups)
    unreadable = tuple(
        record for record in index.documents
        if any(block.values is None for block in record.metadata_blocks)
    )
    status: SuggestionStatus
    if scope == "partial" or index.source_failures or unreadable:
        status = "incomplete"
    elif any(item.number is None for item in occupancy):
        status = "outside-domain"
    else:
        highest = max(
            (item.number for item in occupancy if item.number is not None),
            default=None,
        )
        group = next(
            (item for item in groups
             if highest is None or item.number > highest), None,
        )
        if group is not None:
            proposals = tuple(
                IdentifierProposal(
                    item,
                    f"{contract.identity.directory}/" +
                    contract.identity.filename.replace(
                        "{id}", item.identifier,
                    ),
                    index.find_incoming(item.identifier),
                )
                for item in group.identifiers
                if variant is None or item.variant == variant
            )
            return IdentifierSuggestion(
                index, category, variant, scope, "suggested", occupancy,
                unreadable, group, proposals,
            )
        status = "exhausted"
    return IdentifierSuggestion(
        index, category, variant, scope, status, occupancy, unreadable,
    )
