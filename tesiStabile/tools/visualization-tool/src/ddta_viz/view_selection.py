"""Non-destructive graphical view selection (VIS-SEL01/02).

Use the established RDF acquisition, local query service and Vocabulary
Registry. The selector receives a graph and returns an assertion subset;
it does not read documents, infer triples or issue renderer commands.
"""
from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING

from ddta_rdf import Triple, materialize_graph, select_triples
from rdflib import BNode, Graph, URIRef
from rdflib.namespace import RDF, RDFS
from rdflib.term import Identifier

from .contracts import ClassFilter, ResolvedView, SelectionFilter, validate
from .errors import RuleError
from .graphic_catalog import Catalog, choose_style, resolve_variant_choices
from .rule_authority import primary_owner

if TYPE_CHECKING:
    from ddta_vocabulary.api import Registry


class SelectionError(RuleError):
    """Invalid or unavailable configuration for graphical selection."""


@dataclass(frozen=True)
class ViewSelection:
    """Immutable assertion subset and presentation namespace bindings.

    Counts describe selection stages, not semantic completeness or the
    number of graphical occurrences. Graph materialization is delegated
    to the existing common service.
    """

    triples: frozenset[Triple]
    namespace_bindings: tuple[tuple[str, str], ...]
    input_count: int
    query_count: int

    def graph(self) -> Graph:
        """Return a fresh graph for downstream projection."""
        result = materialize_graph(self.triples)
        for prefix, namespace in self.namespace_bindings:
            result.bind(prefix, namespace, override=True, replace=True)
        return result

    @property
    def statistics(self) -> dict[str, int]:
        """Return deterministic selection counts in a fresh mapping."""
        return {
            "inputTriples": self.input_count,
            "queryTriples": self.query_count,
            "selectedTriples": len(self.triples),
            "excludedByQuery": self.input_count - self.query_count,
            "excludedByView": self.query_count - len(self.triples),
        }


def _unrestricted(spec: SelectionFilter) -> bool:
    """None is unrestricted; an explicit empty inclusion is restrictive."""
    return spec["include"] is None and not spec["exclude"]


def _accept(value: Identifier, spec: SelectionFilter) -> bool:
    """Apply exclusion first and then optional inclusion by RDF identity."""
    text = str(value) if isinstance(value, URIRef) else None
    return (text not in spec["exclude"] and
            (spec["include"] is None or text in spec["include"]))


def _resources(triples: Iterable[Triple]) -> set[Identifier]:
    """Identify resource endpoints, excluding type objects and literals."""
    resources: set[Identifier] = set()
    for subject, predicate, object_ in triples:
        resources.add(subject)
        if predicate != RDF.type and isinstance(object_, (URIRef, BNode)):
            resources.add(object_)
    return resources


def _type_index(triples: Iterable[Triple]) -> dict[Identifier, set[Identifier]]:
    """Index only the type assertions actually available in this subset."""
    indexed: dict[Identifier, set[Identifier]] = defaultdict(set)
    for subject, predicate, object_ in triples:
        if predicate == RDF.type:
            indexed[subject].add(object_)
    return indexed


@dataclass(frozen=True)
class _ClassBounds:
    """Effective bounds over asserted types, never inferred instance types."""

    include: frozenset[str] | None
    exclude: frozenset[str]

    @property
    def restricted(self) -> bool:
        return self.include is not None or bool(self.exclude)

    def accepts(self, rdf_type: Identifier, *, auxiliary: bool = False) -> bool:
        """Inline references do not require a separate visible class slot."""
        text = str(rdf_type)
        return (text not in self.exclude and
                (auxiliary or self.include is None or text in self.include))


def resolve_class_filter(registry: Registry, spec: ClassFilter) -> ClassFilter:
    """Expose the effective class bounds without changing inclusion semantics.

    Use the same explicit hierarchy as graphical selection (VIS-SEL01).
    The returned detached filter has exact IRIs and no further expansion.
    This is also used to present/edit checkbox state in the editor.
    """
    include = None if spec["include"] is None else frozenset(spec["include"])
    exclude = frozenset(spec["exclude"])
    needs_hierarchy = (bool(include) and spec["includeSubclasses"]
                       or bool(exclude) and spec["excludeSubclasses"])
    hierarchy = registry.graph(active_only=False) if needs_hierarchy else None

    def expand(values: frozenset[str], enabled: bool) -> frozenset[str]:
        if not enabled or hierarchy is None:
            return values
        expanded = set(values)
        for value in values:
            for descendant in hierarchy.transitive_subjects(RDFS.subClassOf, URIRef(value)):
                if not isinstance(descendant, URIRef):
                    continue
                declared = registry.lookup(str(descendant), active_only=False)
                if len(declared) > 1:
                    raise SelectionError(f"Ambiguous term authority: {descendant}")
                if declared:
                    primary_owner(registry, str(descendant), "class")
                    expanded.add(str(descendant))
        return frozenset(expanded)

    return {
        "include": None if include is None else sorted(expand(include, spec["includeSubclasses"])),
        "exclude": sorted(expand(exclude, spec["excludeSubclasses"])),
        "includeSubclasses": False,
        "excludeSubclasses": False,
    }


class _Selector:
    """Per-invocation selection; no second vocabulary or mutable cache service."""

    def __init__(
        self, registry: Registry, catalog: Catalog, view: ResolvedView,
    ) -> None:
        """Bind one request to its already acquired vocabulary and rules."""
        self.registry = registry
        self.catalog = catalog
        self.view = view
        self.variants = resolve_variant_choices(catalog, view["variants"])
        self.modules = (None if view["visibleModules"] is None
                        else frozenset(view["visibleModules"]))
        # Reuse the known Registry API; never guess ownership from prefixes.
        # Cache only within this selection invocation.
        self.owner = lru_cache(maxsize=None)(self._owner)

    def _owner(self, term: Identifier) -> str | None:
        """Return unique authority of an available IRI, including inactive."""
        if not isinstance(term, URIRef):
            return None
        found = self.registry.lookup(str(term), active_only=False)
        if len(found) > 1:
            raise SelectionError(f"Ambiguous term authority: {term}")
        return found[0].module if found else None

    def module_visible(self, term: Identifier) -> bool:
        """Only explicit visible-module requests restrict ownership."""
        return self.modules is None or self.owner(term) in self.modules

    def inline_properties(self, triples: frozenset[Triple]) -> frozenset[URIRef]:
        """Identify declared inline-reference primitives using owner styles.

        Actual graph predicates limit the number of style lookups. The
        approved owner default is chosen by the existing catalog helper,
        not from a fixed list of CORE properties.
        """
        predicates = {str(predicate) for _, predicate, _ in triples}
        possible = {
            rule.target for rule in self.catalog.rules
            if (rule.kind == "relation-style" and rule.target in predicates
                and rule.body().get("representation", {}).get("type")
                == "inline-reference")
        }
        result = set()
        for target in sorted(possible):
            preferred = self.variants.get(("relation-style", target))
            try:
                chosen, _ = choose_style(
                    self.catalog, "relation-style", target,
                    preferred_rule=preferred,
                )
            except ValueError:
                # A missing uncontested default is a graphical anomaly,
                # not a reason to block the semantic filter. The projection
                # catalog reports it. Explicit choices have been validated.
                if preferred is not None:
                    raise
                continue
            if chosen is not None:
                representation = chosen.body().get("representation", {})
                if representation.get("type") == "inline-reference":
                    result.add(URIRef(target))
        return frozenset(result)

    def class_bounds(self) -> _ClassBounds:
        """Expand class bounds using the shared explicit selection resolver."""
        exact = resolve_class_filter(self.registry, self.view["classes"])
        return _ClassBounds(
            None if exact["include"] is None else frozenset(exact["include"]),
            frozenset(exact["exclude"]),
        )

    def validate_configuration(
        self, source: frozenset[Triple], inline: frozenset[URIRef]
    ) -> None:
        """Validate explicit values against source identity and vocabulary."""
        if not self.catalog.valid:
            raise SelectionError("Cannot select a view from an invalid graphic catalog")
        if self.modules is not None:
            unknown = self.modules - self.registry.documents.keys()
            if unknown:
                raise SelectionError(f"Unknown visible modules: {sorted(unknown)}")
        for field, kind in (("classes", "class"), ("properties", "property")):
            spec = self.view[field]
            for value in (*(spec["include"] or ()), *spec["exclude"]):
                if field == "properties" and value == str(RDF.type):
                    raise SelectionError(
                        "rdf:type is identity metadata, not a visual property"
                    )
                primary_owner(self.registry, value, kind)
        focus = self.view["focus"]
        if focus is not None:
            for value in focus["properties"] or []:
                if value == str(RDF.type):
                    raise SelectionError("rdf:type is not a navigable link")
                primary_owner(self.registry, value, "property")
        individuals = {str(value) for value in _resources(source)
                       if isinstance(value, URIRef)}
        selection = self.view["individuals"]
        requested = set(selection["include"] or ()) | set(selection["exclude"])
        if focus is not None:
            requested.add(focus["root"])
        unknown = requested - individuals
        if unknown:
            raise SelectionError(f"Unknown individual or focus: {sorted(unknown)}")
        targets = {str(object_) for _, predicate, object_ in source
                   if predicate in inline and isinstance(object_, URIRef)}
        specs = self.view["characterizations"]
        for value in set(specs["include"] or ()) | set(specs["exclude"]):
            if value in targets:
                continue
            declarations = self.registry.lookup(value, active_only=False)
            excluded_categories = {
                "class", "property", "object-property", "datatype-property",
                "annotation-property",
            }
            if (len(declarations) != 1
                    or excluded_categories.intersection(declarations[0].categories)):
                raise SelectionError(f"Unknown or invalid characterization: {value}")

    def properties(self, scope: frozenset[Triple]) -> frozenset[Identifier]:
        """Evaluate ordinary properties; rdf:type is selected separately."""
        spec = self.view["properties"]
        return frozenset(predicate for _, predicate, _ in scope
                         if predicate != RDF.type and _accept(predicate, spec)
                         and self.module_visible(predicate))

    def eligible_types(
        self, indexed: dict[Identifier, set[Identifier]], bounds: _ClassBounds,
        individual: Identifier, *, auxiliary: bool = False,
    ) -> frozenset[Identifier]:
        """Keep exactly the compatible, explicitly asserted type statements."""
        return frozenset(
            rdf_type for rdf_type in indexed.get(individual, ())
            if (self.module_visible(rdf_type)
                and bounds.accepts(rdf_type, auxiliary=auxiliary))
        )

    def structural_nodes(
        self, scope: frozenset[Triple], indexed: dict[Identifier, set[Identifier]],
        bounds: _ClassBounds, inline_targets: set[Identifier],
    ) -> tuple[set[Identifier], dict[Identifier, frozenset[Identifier]]]:
        """Select structural resources; inline references are separate slots."""
        allowed = {}
        for resource in _resources(scope) - inline_targets:
            if not _accept(resource, self.view["individuals"]):
                continue
            types = self.eligible_types(indexed, bounds, resource)
            # If types or modules are explicitly restricted, require at
            # least one matching assertion. Never promote a hidden subtype.
            if (bounds.restricted or self.modules is not None) and not types:
                continue
            allowed[resource] = types
        return set(allowed), allowed

    def focus_nodes(
        self, scope: frozenset[Triple], visible: set[Identifier],
        properties: frozenset[Identifier], inline: frozenset[URIRef],
    ) -> set[Identifier]:
        """Traverse only enabled resource links in either RDF direction.

        Focus controls nodes, not predicates of the resulting induced
        subgraph. Inline characterizations decorate hosts and never expand
        navigation to unrelated hosts.
        """
        focus = self.view["focus"]
        if focus is None:
            return visible
        root = URIRef(focus["root"])
        if root not in visible:
            return set()
        traversal = properties - inline
        if focus["properties"] is not None:
            traversal &= frozenset(URIRef(value) for value in focus["properties"])
        adjacency: dict[Identifier, set[Identifier]] = defaultdict(set)
        for subject, predicate, object_ in scope:
            if predicate in traversal and subject in visible and object_ in visible:
                adjacency[subject].add(object_)
                adjacency[object_].add(subject)
        seen = {root}
        pending = deque([(root, 0)])
        while pending:
            current, depth = pending.popleft()
            if focus["depth"] is not None and depth >= focus["depth"]:
                continue
            for other in adjacency[current] - seen:
                seen.add(other)
                pending.append((other, depth + 1))
        return seen

    def auxiliary_nodes(
        self, scope: frozenset[Triple], visible: set[Identifier],
        indexed: dict[Identifier, set[Identifier]], bounds: _ClassBounds,
        properties: frozenset[Identifier], inline: frozenset[URIRef],
    ) -> dict[Identifier, frozenset[Identifier]]:
        """Retain explicitly enabled inline characterizations for visible hosts."""
        allowed = {}
        for subject, predicate, target in scope:
            if (subject not in visible or predicate not in inline
                    or predicate not in properties
                    or not isinstance(target, (URIRef, BNode))):
                continue
            if not _accept(target, self.view["characterizations"]):
                continue
            # Structural inclusion is independent, but explicit individual
            # exclusion also excludes that RDF identity as a characterization.
            if (isinstance(target, URIRef)
                    and str(target) in self.view["individuals"]["exclude"]):
                continue
            if self.modules is not None:
                owner = self.owner(target)
                if owner is not None and owner not in self.modules:
                    continue
            types = self.eligible_types(indexed, bounds, target, auxiliary=True)
            if indexed.get(target) and not types:
                continue
            # An ontology-defined value may lack its type assertion in the
            # input. Preserve the reference only, never create a type triple.
            if (self.modules is not None and not types
                    and self.owner(target) is None):
                continue
            allowed[target] = types
        return allowed

    def filter(
        self, source: frozenset[Triple], scope: frozenset[Triple],
        inline: frozenset[URIRef],
    ) -> frozenset[Triple]:
        """Return an assertion subset, with no dangling excluded attachments."""
        bounds = self.class_bounds()
        if (self.modules is None and self.view["focus"] is None
                and all(_unrestricted(self.view[key]) for key in
                        ("classes", "properties", "individuals", "characterizations"))):
            return scope
        indexed = _type_index(scope)
        properties = self.properties(scope)
        inline_targets = {
            object_ for _, predicate, object_ in source
            if predicate in inline and isinstance(object_, (URIRef, BNode))
        }
        visible, types = self.structural_nodes(scope, indexed, bounds, inline_targets)
        visible = self.focus_nodes(scope, visible, properties, inline)
        auxiliary = self.auxiliary_nodes(
            scope, visible, indexed, bounds, properties, inline
        )
        result = set()
        for triple in scope:
            subject, predicate, object_ = triple
            if predicate == RDF.type:
                if ((subject in visible and object_ in types.get(subject, ()))
                        or object_ in auxiliary.get(subject, ())):
                    result.add(triple)
            elif subject in visible and predicate in properties:
                if predicate in inline:
                    if object_ in auxiliary:
                        result.add(triple)
                elif object_ in visible or not isinstance(object_, (URIRef, BNode)):
                    result.add(triple)
        return frozenset(result)


def select_view(
    graph: Graph, registry: Registry, catalog: Catalog, view: ResolvedView,
) -> ViewSelection:
    """Apply a resolved graphical view to an already acquired RDF graph.

    Args:
        graph: Input assertions, including the original RDF term identities.
        registry: The established Vocabulary Registry for all available modules.
        catalog: Compiled rule snapshot, used to identify inline references.
        view: Versioned, resolved view with explicit include/exclude semantics.

    Returns:
        An immutable subset; materialization never mutates the input.

    Raises:
        SelectionError: Invalid view, unknown filter, or unavailable feature.
        RdfQueryError: Shared local CONSTRUCT validation/evaluation failure.

    References:
        VIS-SEL01/02, RDF-Q01/02/03.
    """
    try:
        validate("view", view)
        original = frozenset(graph)
        selector = _Selector(registry, catalog, view)
        inline = selector.inline_properties(original)
        selector.validate_configuration(original, inline)
    except ValueError as exc:
        if isinstance(exc, SelectionError):
            raise
        raise SelectionError(str(exc)) from exc

    # Reuse the DOC-05 shared query engine; no SELECT or raw Graph.query.
    scope = (original if view["query"] is None
             else select_triples(original, view["query"]))
    try:
        selected = selector.filter(original, scope, inline)
    except ValueError as exc:
        if isinstance(exc, SelectionError):
            raise
        raise SelectionError(str(exc)) from exc
    if not selected <= original:
        raise SelectionError("Selection produced assertions outside the input graph")
    return ViewSelection(
        selected, tuple((str(prefix or ""), str(namespace))
                        for prefix, namespace in graph.namespaces()),
        len(original), len(scope),
    )
