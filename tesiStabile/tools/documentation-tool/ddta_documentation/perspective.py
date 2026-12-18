"""Apply declared presentation policies to document selections (DP-01–08)."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import replace

from .nature_models import DocumentNatureSnapshot
from .navigation import walk_documents
from .navigation_models import NavigationResult
from .perspective_models import (
    ContextContribution, DocumentPerspective, PerspectiveItem,
)
from .schema_models import PerspectiveSchema
from .selection_models import DocumentSelection, DocumentSelectionItem


def _check_revision(
    selection: DocumentSelection, natures: DocumentNatureSnapshot,
) -> None:
    """Reject mixed snapshots and foreign original records."""
    nav = selection.navigation
    if natures.navigation is not nav:
        raise ValueError("Selection and nature snapshot must share a view.")
    records = nav.index.by_path
    if (natures.by_path.keys() != records.keys()
            or len(natures.resolutions) != len(records)):
        raise ValueError("Nature snapshot does not cover the same records.")
    if any(item.record is not records[path]
           for path, item in natures.by_path.items()):
        raise ValueError("Nature snapshot contains foreign records.")
    resolved_paths = {item.record.project_path for item in natures.resolutions}
    if resolved_paths != records.keys():
        raise ValueError("Nature snapshot contains inconsistent paths.")
    for item in natures.resolutions:
        if natures.by_path[item.record.project_path] is not item:
            raise ValueError("Inconsistent nature observation.")
    seen: set[str] = set()
    for item in selection.items:
        path = item.record.project_path
        if records.get(path) is not item.record or path in seen:
            raise ValueError("Selection contains foreign or repeated records.")
        seen.add(path)


def _classify(
    base: DocumentSelectionItem, natures: DocumentNatureSnapshot,
    policy: PerspectiveSchema,
) -> PerspectiveItem:
    """Assign the initial role or exclusion from the declared policy."""
    nature = natures.by_path[base.record.project_path]
    if not base.included:
        return PerspectiveItem(nature, base, None, "base-excluded", ())
    if nature.status == "not-applicable":
        return PerspectiveItem(nature, base, "project-document", None, ())
    if nature.status == "unresolved":
        if policy.include_unresolved:
            return PerspectiveItem(nature, base, "unresolved", None, ())
        return PerspectiveItem(nature, base, None, "nature-unresolved", ())
    if (policy.primary_natures is None
            or nature.nature in policy.primary_natures):
        return PerspectiveItem(nature, base, "primary", None, ())
    return PerspectiveItem(nature, base, None, "nature-mismatch", ())


def apply_document_perspective(
    selection: DocumentSelection, natures: DocumentNatureSnapshot, *,
    perspective: str,
) -> DocumentPerspective:
    """Apply one named normative presentation without changing the model.

    Args:
        selection: Explicit base selection, including its original exclusions.
        natures: Previously resolved nature snapshot of that same navigation.
        perspective: Exact profile name from the current common contract.

    Returns:
        Immutable presentation roles, excluded candidates, original nature
        and selection evidence, and one ancestor walk per primary when
        declared. Primary roles never arise from context expansion.

    Raises:
        ValueError: Unknown perspective or inconsistent input revisions.

    Notes:
        A context walk may reach an observed ancestor outside the included
        base candidates, but never expands the acquisition scope. It uses
        the existing navigation API and only usable parent edges. An
        ancestor already primary keeps that role; otherwise its context
        role takes precedence over unresolved candidate retention. Actual
        nature and original exclusion evidence remain unchanged.

    References:
        DP-01–08, DN-01–07, DL-01–07, NT-01–07.
    """
    _check_revision(selection, natures)
    profiles = selection.navigation.index.schema.common.perspectives
    if not isinstance(perspective, str) or perspective not in profiles:
        raise ValueError(f"Unknown document perspective: {perspective!r}")
    policy = profiles[perspective]
    items = {
        base.record.project_path: _classify(base, natures, policy)
        for base in selection.items
    }
    # Freeze the primary roots before any context is included.
    primary_paths = tuple(sorted(
        path for path, item in items.items() if item.role == "primary"
    ))
    walks: list[NavigationResult] = []
    contributions: dict[str, list[ContextContribution]] = defaultdict(list)

    if policy.ancestor_context:
        for path in primary_paths:
            walk = walk_documents(
                selection.navigation, (path,),
                direction="ancestors", max_depth=None,
            )
            walks.append(walk)
            for visit in walk.visits:
                if visit.depth == 0:
                    continue
                contributions[visit.record.project_path].append(
                    ContextContribution(walk, visit),
                )

    for path, reasons in contributions.items():
        evidence = tuple(reasons)
        original = items.get(path)
        if original is None:
            items[path] = PerspectiveItem(
                natures.by_path[path], None, "context", None, evidence,
            )
        elif original.role == "primary":
            items[path] = replace(original, context_contributions=evidence)
        else:
            items[path] = replace(
                original, role="context", exclusion=None,
                context_contributions=evidence,
            )

    return DocumentPerspective(
        selection, natures, perspective, policy,
        tuple(items[path] for path in sorted(items)), tuple(walks),
    )
