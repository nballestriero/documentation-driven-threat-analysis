"""Consume the modular rule snapshot using the existing projection index.

VIS-RULE01/02, VIS-ARCH01: the projection capability scope is internal to
the incremental migration. It is not the user's semantic module filter.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING

from rdflib import Graph

from .catalog import Catalog as ProjectionIndex
from .contracts import ResolvedView
from .errors import RuleError
from .graphic_catalog import (Catalog, Check, Rule, choose_style,
                              resolve_variant_choices)
from .graphic_model import GraphicModel
from .model_builder import build_graphic_model
from .project_view import project
from .primitive_features import configure_projections
from .view_selection import SelectionError, ViewSelection, select_view

if TYPE_CHECKING:
    from ddta_vocabulary.api import Registry


@dataclass(frozen=True)
class PreparedRules:
    """One-use projection index resolved solely from the compiled snapshot."""

    index: ProjectionIndex
    checks: tuple[Check, ...]
    selected_rule_ids: tuple[str, ...]


def prepare_rules(
    catalog: Catalog, *, projection_modules: Iterable[str],
    variants: Mapping[str, str] | None = None,
) -> PreparedRules:
    """Resolve owner styles and preserve dependent declaration order.

    Args:
        catalog: Immutable acquired knowledge, including inactive modules.
        projection_modules: Modules whose primitives are implemented by this
            projection path. This is a migration scope, not visibleModules.

    Returns:
        The existing projection index, chosen identities and findings.

    Raises:
        RuleError: Invalid knowledge, incomplete capability scope or absent
            global presentation rule. A local competing style is omitted
            with a warning instead of replacing another definition.

    Notes:
        Explicit choices within the supported profile are local to the view.
        Compound graphical declarations use the same projection path.
    """
    if not catalog.valid:
        raise RuleError("Invalid compiled graphic catalog")
    modules = frozenset(projection_modules)
    if not modules or modules - set(catalog.module_order):
        raise RuleError("Unknown or empty projection capability scope")
    for module, dependencies in catalog.dependencies:
        if module in modules and not set(dependencies) <= modules:
            raise RuleError(f"Missing projection prerequisites for {module}")

    try:
        choices = resolve_variant_choices(catalog, variants or {}, available_modules=modules)
    except ValueError as exc:
        raise SelectionError(str(exc)) from exc
    checks = list(catalog.checks)
    slots: dict[tuple[str, str | None], list[Rule]] = {}
    selected = []
    order = {module: index for index, module in enumerate(catalog.module_order)}
    for rule in catalog.rules:
        if rule.module not in modules:
            continue
        if rule.kind == "projection-rule":
            selected.append(rule)
        else:
            slots.setdefault((rule.kind, rule.target), []).append(rule)

    for (kind, target), candidates in sorted(
        slots.items(), key=lambda item: (item[0][0], item[0][1] or "")
    ):
        try:
            chosen, warnings = choose_style(
                catalog, kind, target, visible_modules=modules,
                preferred_rule=choices.get((kind, target)),
            )
        except ValueError as exc:
            if (kind, target) in choices:
                raise SelectionError(str(exc)) from exc
            if kind == "global-label-style":
                raise RuleError(str(exc)) from exc
            checks.append(Check(
                "warning", "VIZ-PROJECTION-STYLE-UNRESOLVED", str(exc),
                tuple(rule.id for rule in candidates),
                tuple(rule.origin for rule in candidates),
            ))
            continue
        if chosen is not None:
            selected.append(chosen)
            checks.extend(warnings)

    # Preserve the guide's declared order, including containment precedence.
    # Do not alphabetically resort declaration records or dispatch by ontology.
    selected.sort(key=lambda rule: (
        order[rule.module], rule.origin.guide, rule.origin.start, rule.id,
    ))
    return PreparedRules(
        ProjectionIndex.from_rules(selected, dict(catalog.prefixes)),
        tuple(checks), tuple(rule.id for rule in selected),
    )


@dataclass(frozen=True)
class ProjectedView:
    """Internal increment result; not the public VisualizationResult yet."""

    selection: ViewSelection
    model: GraphicModel
    rules: PreparedRules
    diagnostics: tuple[dict, ...]


def project_selected(
    graph: Graph, registry: Registry, catalog: Catalog, view: ResolvedView, *,
    projection_modules: Iterable[str],
) -> ProjectedView:
    """Select and project with one rule snapshot, without changing RDF input.

    Args:
        graph: Already parsed source assertions.
        registry: Full vocabulary knowledge, independent of graphical filters.
        catalog: Compiled rule declarations and asset snapshots.
        view: Resolved view configuration.
        projection_modules: Internal currently supported projection modules.

    Returns:
        Selected assertions, a detached Graphic Model, internal resolved
        rules and separate projection diagnostics.

    Notes:
        The existing strict historical CLI is unchanged. For interactive
        views, locally unavailable graphical roles are reported and omitted.
        No renderer or document dependency is introduced here.
    """
    selection = select_view(graph, registry, catalog, view)
    prepared = prepare_rules(catalog, projection_modules=projection_modules,
                             variants=view["variants"])
    prepared.index.set_semantic_hierarchy(registry.graph(active_only=False))
    configure_projections(prepared.index)
    selected_graph = selection.graph()
    # Binding changes presentation names on a fresh graph only.
    for prefix, namespace in catalog.prefixes:
        selected_graph.bind(prefix, namespace, override=True, replace=True)
    # Detect graphically incomplete participant membership without retaining
    # excluded individuals or inferring new assertions in the selected graph.
    omitted_roles = set()
    for record in prepared.index.classes.values():
        role = record.get("projection", {}).get("concurrentComposition", {}).get("participantRelation")
        if role:
            predicate = prepared.index.term_iri(selected_graph, role)
            for subject, target in graph.subject_objects(predicate):
                if (subject, predicate, target) not in selected_graph:
                    omitted_roles.add((str(subject), role))
    ir = project(selected_graph, prepared.index, view=view["projectionMode"],
                 strict=False, partial=True, omitted_compound_roles=frozenset(omitted_roles))
    model = build_graphic_model(ir, prepared.index)
    return ProjectedView(selection, model, prepared, tuple(ir["diagnostics"]))
