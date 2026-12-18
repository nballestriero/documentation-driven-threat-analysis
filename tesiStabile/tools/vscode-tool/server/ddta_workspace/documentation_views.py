"""Read-only documentary selection and RDF composition transport."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING
from uuid import uuid4

from .documentation_workspace import DocumentationSnapshot, DocumentationWorkspace
from .positions import position

if TYPE_CHECKING:
    from ddta_documentation import (
        DocumentNavigation, DocumentPerspective, DocumentRecord,
        DocumentSelection, ReferenceConstraintCheck, NavigationResult,
        TurtleView,
    )
    from .workspace import Snapshot


def _fields(value: object, names: set[str]) -> None:
    """Require the current exact JSON contract, not silently ignored options."""
    if not isinstance(value, dict) or set(value) != names:
        raise ValueError(f"Expected fields: {', '.join(sorted(names))}")


def _strings(value: object) -> tuple[str, ...]:
    """Accept an explicit JSON array of strings."""
    if not isinstance(value, list) or any(not isinstance(s, str) for s in value):
        raise ValueError("Expected an array of strings.")
    return tuple(value)


def _document(record: DocumentRecord, root: Path) -> dict:
    """Project exact physical source identity and observed metadata."""
    metadata = record.metadata or {}
    title = metadata.get("title")
    return {
        "projectPath": record.project_path,
        "uri": root.joinpath(*record.project_path.split("/")).as_uri(),
        "identifier": record.identifier,
        "category": record.declared_type.category if record.declared_type else None,
        "title": title if isinstance(title, str) else None,
        "projectDocument": record.project_document_name,
    }


def _edge(check: ReferenceConstraintCheck) -> dict:
    """Keep written occurrence, resolution outcome and verified fence span."""
    ref = check.reference
    relation = ref.relation
    target = ref.target.document if ref.target else None
    span = relation.block.fence.span
    source = relation.source.document.source
    return {
        "source": relation.source.project_path, "kind": relation.kind,
        "targetId": relation.target_id,
        "target": target.project_path if target else None,
        "status": ref.status, "parentCategory": check.parent_category,
        "selfReference": check.self_reference, "itemIndex": relation.item_index,
        "range": {"start": position(source, span.start),
                  "end": position(source, span.end)},
    }


def _walk(walk: NavigationResult) -> dict:
    """Preserve visits, bounds and blocked edges without another traversal."""
    return {
        "seeds": list(walk.seeds), "direction": walk.direction,
        "maxDepth": walk.max_depth,
        "visits": [{"projectPath": v.record.project_path, "depth": v.depth}
                   for v in walk.visits],
        "boundary": [v.record.project_path for v in walk.boundary],
        "traversed": [_edge(check) for check in walk.traversed],
        "blocked": [_edge(check) for check in walk.blocked],
    }


def _selection(result: DocumentSelection | DocumentPerspective, root: Path) -> dict:
    """Project the native roles and selection evidence, including exclusions."""
    from ddta_documentation import DocumentPerspective

    perspective = result if isinstance(result, DocumentPerspective) else None
    base = perspective.selection if perspective else result
    rows = []
    for item in result.items:
        original = item.base_item if perspective else item
        row = _document(item.record, root)
        row.update({
            "included": item.included,
            "role": item.role if perspective else ("selected" if item.included else None),
            "exclusion": item.exclusion,
            "explicit": original.explicit if original else False,
            "walkContributions": [
                {"walkIndex": c.walk_index, "depth": c.visit.depth}
                for c in original.contributions
            ] if original else [],
            "baseExclusion": original.exclusion if original else None,
            "nature": item.nature_resolution.nature if perspective else None,
            "contextFor": [c.primary.project_path for c in item.context_contributions]
            if perspective else [],
        })
        rows.append(row)
    return {
        "perspective": perspective.name if perspective else None,
        "items": rows, "walks": [_walk(w) for w in base.walks],
        "contextWalks": [_walk(w) for w in perspective.context_walks]
        if perspective else [],
    }


def _view_origins(view: TurtleView) -> list[dict]:
    """Summarize retained original assertions by source, not generated lines."""
    counts: dict[str, int] = {}
    ranges: dict[str, dict[tuple[int, int], dict]] = {}
    for triple in view.triples:
        origins = view.origins(triple)
        for path in {origin.source.project_path for origin in origins}:
            counts[path] = counts.get(path, 0) + 1
        for origin in origins:
            path = origin.source.project_path
            region = origin.contribution.region
            rdf = origin.source.rdf
            assert rdf is not None
            ranges.setdefault(path, {})[(region.start, region.end)] = {
                "start": position(rdf.text, region.start),
                "end": position(rdf.text, region.end),
            }
    return [{"projectPath": path, "tripleCount": count,
             "regions": [ranges[path][key] for key in sorted(ranges[path])]}
            for path, count in sorted(counts.items())]


class DocumentationViews:
    """Coordinate native navigation and composition on one immutable revision."""

    def __init__(self, workspace: DocumentationWorkspace) -> None:
        self.workspace = workspace
        self._capture: DocumentationSnapshot | None = None
        self._navigation: DocumentNavigation | None = None
        self._token: str | None = None

    def _current(self, snapshot: Snapshot) -> DocumentationSnapshot:
        """Invalidate previous selections whenever any captured source changes."""
        try:
            captured = self.workspace.capture(snapshot)
            if captured is None:
                raise ValueError("Document methodology is not enabled for this project.")
            if captured is not self._capture:
                from ddta_documentation import build_document_navigation

                self._navigation = build_document_navigation(
                    captured.index, scope=captured.scope,
                )
                self._capture = captured
                self._token = uuid4().hex
            return captured
        except Exception:
            self._capture = None
            self._navigation = None
            self._token = None
            raise

    def _require(self, snapshot: Snapshot, token: object) -> DocumentationSnapshot:
        captured = self._current(snapshot)
        if token != self._token:
            raise ValueError("Document view context changed; restart selection.")
        return captured

    def _header(self, captured: DocumentationSnapshot) -> dict:
        assert self._navigation is not None
        return {"token": self._token, "revision": captured.workspace.revision,
                "scope": captured.scope,
                "coverageComplete": self._navigation.resolution.coverage_complete,
                "unresolvedIdentityPaths": list(
                    self._navigation.resolution.unresolved_identity_paths)}

    def context(self, snapshot: Snapshot, params: dict) -> dict:
        """Expose current paths and policy names for explicit user selection."""
        _fields(params, set())
        captured = self._current(snapshot)
        schema = captured.index.schema
        return {
            **self._header(captured),
            "documents": [_document(r, self.workspace.config.root)
                          for r in captured.index.documents],
            "categories": list(schema.categories),
            "perspectives": list(schema.common.perspectives),
            "excludedPaths": list(captured.index.excluded_paths),
            "modelSources": sorted(set(captured.rdf_sources)
                                   | set(captured.unavailable_rdf_paths)),
        }

    def _select(self, spec: dict) -> DocumentSelection | DocumentPerspective:
        """Delegate union, walks, category filters and perspective to native APIs."""
        from ddta_documentation import (
            apply_document_perspective, resolve_document_natures,
            select_documents, walk_documents,
        )

        _fields(spec, {"paths", "walks", "categories",
                       "includeProjectDocument", "perspective"})
        assert self._navigation is not None
        paths = _strings(spec["paths"])
        categories = None if spec["categories"] is None else _strings(spec["categories"])
        if not isinstance(spec["walks"], list):
            raise ValueError("Expected an array of walks.")
        walks = []
        for request in spec["walks"]:
            _fields(request, {"seeds", "direction", "maxDepth"})
            walks.append(walk_documents(
                self._navigation, _strings(request["seeds"]),
                direction=request["direction"], max_depth=request["maxDepth"],
            ))
        result = select_documents(
            self._navigation, paths=paths, walks=walks, categories=categories,
            include_project_document=spec["includeProjectDocument"],
        )
        if spec["perspective"] is None:
            return result
        return apply_document_perspective(
            result, resolve_document_natures(self._navigation),
            perspective=spec["perspective"],
        )

    def selection(self, snapshot: Snapshot, params: dict) -> dict:
        """Return a navigable read-only result from an explicit selection."""
        _fields(params, {"token", "selection"})
        captured = self._require(snapshot, params["token"])
        selected = self._select(params["selection"])
        return {**self._header(captured),
                **_selection(selected, self.workspace.config.root)}

    def composition(self, snapshot: Snapshot, params: dict) -> dict:
        """Compose and optionally query captured model RDF; never write a file."""
        from ddta_documentation import (
            compose_document_context, compose_project_context,
            export_turtle_view, select_turtle_view,
        )

        _fields(params, {"token", "mode", "selection", "query", "allowPartial"})
        captured = self._require(snapshot, params["token"])
        if type(params["allowPartial"]) is not bool:
            raise ValueError("allowPartial must be a boolean.")
        query = params["query"]
        if query is not None and (not isinstance(query, str) or not query.strip()):
            raise ValueError("Expected a non-empty local CONSTRUCT query or null.")
        root = self.workspace.config.root
        selected = None
        if params["mode"] == "documents":
            selected = self._select(params["selection"])
            context = compose_document_context(
                selected, project_root=root, sources=captured.rdf_sources,
            )
        elif params["mode"] == "project" and params["selection"] is None:
            # Workspace acquisition failures without a native source cannot
            # be classified as I/O or decode failures on this evidence alone.
            if captured.unavailable_rdf_paths:
                raise ValueError("Unavailable project RDF sources: "
                                 + ", ".join(captured.unavailable_rdf_paths))
            context = compose_project_context(
                captured.rdf_sources, project_root=root, scope=captured.scope,
            )
        else:
            raise ValueError("Expected documents mode or project mode without selection.")
        response = {
            **self._header(captured), "mode": params["mode"],
            "selection": _selection(selected, root) if selected is not None else None,
            "sources": [{"projectPath": s.project_path, "uri": s.path.as_uri(),
                         "role": s.role, "status": s.status,
                         "error": s.rdf.error if s.rdf is not None else
                         "Shared RDF contribution unavailable."}
                        for s in context.sources],
            "rdfComplete": context.rdf_complete,
            "availableTripleCount": len(context.available_triples),
            "requiresPartialConfirmation": not context.rdf_complete and not params["allowPartial"],
            "query": query, "turtle": None, "tripleCount": None, "origins": [],
        }
        if response["requiresPartialConfirmation"]:
            return response
        view = select_turtle_view(context, query, allow_partial=params["allowPartial"])
        response.update(turtle=export_turtle_view(view), tripleCount=len(view.triples),
                        origins=_view_origins(view))
        return response
