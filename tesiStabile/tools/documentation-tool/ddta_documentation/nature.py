"""Resolve declared nature over existing navigation evidence (NT-01–07)."""
from __future__ import annotations

from dataclasses import replace
from types import MappingProxyType

from .document_models import DocumentRecord
from .navigation import _resolved_target, _usable
from .navigation_models import DocumentNavigation
from .nature_models import DocumentNatureSnapshot, NatureResolution


def _observe(
    navigation: DocumentNavigation, record: DocumentRecord,
) -> NatureResolution:
    """Read a local rule or retain the admissible immediate inheritance edge."""
    if record.project_document_name:
        return NatureResolution(record, "not-applicable")
    contract, identifier = record.declared_type, record.identifier
    if contract is None or identifier is None:
        return NatureResolution(
            record, "unresolved", reason="identity-unresolved",
        )
    nature = contract.local_nature(identifier)
    if nature is not None:
        return NatureResolution(record, "resolved", nature=nature)

    checks = tuple(
        check for check in navigation.outgoing.get(record.project_path, ())
        if check.reference.relation.kind == "parent"
    )
    if not checks:
        return NatureResolution(
            record, "unresolved", reason="parent-not-observed",
        )
    if len(checks) != 1 or not _usable(checks[0]):
        return NatureResolution(
            record, "unresolved", reason="parent-unusable",
            parent_checks=checks,
        )
    target = _resolved_target(checks[0])
    assert target is not None
    # This intermediate observation is evaluated after its target.
    # It remains unresolved until a terminal nature is established.
    return NatureResolution(
        record, "unresolved", reason="parent-nature-unresolved",
        parent_checks=checks, inherited_from=target,
    )


def resolve_document_natures(
    navigation: DocumentNavigation,
) -> DocumentNatureSnapshot:
    """Resolve effective nature without a second reference-resolution pass.

    Args:
        navigation: Existing immutable navigation view and its coverage.

    Returns:
        One immutable nature observation per acquired physical document.
        Local rules do not depend on parent validity or global identity
        uniqueness. Inherited rules require a usable observed parent.

    Raises:
        DocumentSchemaError: A valid identifier lacks its normative mapping
            for an identityGroup rule.

    Notes:
        No validity assertion, diagnostic, selection, parsing or I/O is
        performed. The functional inheritance graph is walked iteratively
        with memoization; cycles mark only their actual members. A prefix
        leading into a cycle remains unresolved for its parent's nature.
        Each record and original parent check remains locatable.

    References:
        NT-01–07.
    """
    observations = {
        record.project_path: _observe(navigation, record)
        for record in navigation.index.documents
    }
    outcomes = {
        path: item for path, item in observations.items()
        if item.inherited_from is None
    }

    for path in observations:
        chain: list[str] = []
        positions: dict[str, int] = {}
        current = path
        while current not in outcomes and current not in positions:
            positions[current] = len(chain)
            chain.append(current)
            parent = observations[current].inherited_from
            assert parent is not None
            current = parent.project_path

        if current in positions:
            start = positions[current]
            for member in chain[start:]:
                outcomes[member] = replace(
                    observations[member], reason="inheritance-cycle",
                )
            chain = chain[:start]

        for member in reversed(chain):
            item = observations[member]
            assert item.inherited_from is not None
            parent_result = outcomes[item.inherited_from.project_path]
            outcomes[member] = (
                replace(item, status="resolved", nature=parent_result.nature,
                        reason=None)
                if parent_result.status == "resolved" else item
            )

    # Reconstruct index order rather than the order of graph traversal.
    ordered = {path: outcomes[path] for path in observations}
    return DocumentNatureSnapshot(
        navigation, tuple(ordered.values()), MappingProxyType(ordered),
    )
