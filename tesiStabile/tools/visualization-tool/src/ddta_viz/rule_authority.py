"""Validate rule ownership and explicit graphical dependency order."""
from __future__ import annotations

from collections.abc import Mapping, Iterable
from graphlib import TopologicalSorter, CycleError
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ddta_vocabulary.api import Registry


def primary_owner(registry: Registry, iri: str, kind: str) -> str:
    """Resolve the unique declared authority of a graphical target.

    Args:
        registry: Available vocabulary, including inactive declarations.
        iri: Full RDF identifier, resolved by the caller.
        kind: Required category, class or property.

    Returns:
        Module that uniquely declares the target with the expected category.

    Raises:
        ValueError: Unknown, ambiguous or incorrectly typed target.

    References:
        VIS-RULE02.
    """
    categories = {
        "class": {"class"},
        "property": {"property", "object-property", "datatype-property",
                     "annotation-property"},
    }
    if kind not in categories:
        raise ValueError(f"Unknown target category: {kind}")
    declarations = registry.lookup(iri, active_only=False)
    if len(declarations) != 1:
        raise ValueError(f"Unresolved or ambiguous authority: {iri}")
    term = declarations[0]
    if not categories[kind].intersection(term.categories):
        raise ValueError(f"Target is not a {kind}: {iri}")
    return term.module


def require_primary_authority(
    registry: Registry, module: str, iri: str, kind: str,
) -> None:
    """Reject primary styling of a term belonging to another module.

    Args:
        registry: Available vocabulary.
        module: Declaring graphical module.
        iri: Full target identifier.
        kind: Class or property.

    Raises:
        ValueError: Authority missing, ambiguous or owned by another module.

    Notes:
        This strict helper is for callers requiring an owner's primary
        rule. The graphic catalog reports foreign declarations instead of
        treating them as ownership transfers. Explicit contextual selection
        remains separate from the ownership test.
    References:
        VIS-RULE02, VIS-RULE03.
    """
    owner = primary_owner(registry, iri, kind)
    if module != owner:
        raise ValueError(f"{module} cannot define primary rule for {iri}; "
                         f"owner is {owner}")


def dependency_order(
    dependencies: Mapping[str, Iterable[str]],
) -> tuple[str, ...]:
    """Order explicit dependencies without assuming ontology names.

    Args:
        dependencies: Available graphical module IDs and their prerequisites.

    Returns:
        Deterministic topological order, prerequisites before dependants.

    Raises:
        ValueError: Unknown prerequisite or dependency cycle.

    Notes:
        This function orders only supplied edges; acquisition of ontology
        imports and optional composition edges is a separate responsibility.
        Ready modules are sorted to eliminate guide-order dependence.
    References:
        VIS-RULE04.
    """
    graph = {module: sorted(set(required))
             for module, required in dependencies.items()}
    for module, required in graph.items():
        missing = set(required) - graph.keys()
        if missing:
            raise ValueError(f"{module}: missing dependencies {sorted(missing)}")
    sorter = TopologicalSorter({k: graph[k] for k in sorted(graph)})
    try:
        sorter.prepare()
    except CycleError as exc:
        raise ValueError(f"Graphical dependency cycle: {exc.args[1]}") from exc
    result = []
    while sorter.is_active():
        ready = sorted(sorter.get_ready())
        result.extend(ready)
        sorter.done(*ready)
    return tuple(result)
