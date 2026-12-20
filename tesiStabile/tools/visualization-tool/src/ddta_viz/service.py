"""Public Visualization Service Facade (VIS-F01/04/05, VIS-API01/02).

All acquisition is explicit. No editor, documents, domain validator, file
paths, SPARQL implementation or graphical primitive is embedded here.
"""
from __future__ import annotations

from collections.abc import Iterable
from copy import deepcopy
import re
from types import MappingProxyType
from typing import Any

from ddta_rdf import RdfParseError, RdfQueryError, parse_turtle_text

from .backend import MermaidBackend, RendererBackend
from .contracts import VisualizationRequest, validate
from .errors import RuleError
from .knowledge import VisualizationKnowledge
from .projection_catalog import project_selected
from .result import RenderedArtifact, make_result
from .revisions import revision
from .view_selection import SelectionError
from .visualization_diagnostics import (
    catalog_findings, failure, ordered, projection_findings,
)


class VisualizationService:
    """Reusable, project-stateless facade with explicitly injected backends."""

    def __init__(self, backends: Iterable[RendererBackend] | None = None) -> None:
        """Register available textual backend strategies, not ontology modules."""
        mapping = {}
        for backend in (MermaidBackend(),) if backends is None else backends:
            if (not re.fullmatch(r"[a-z][a-z0-9_-]*", backend.format)
                    or not backend.revision
                    or not re.fullmatch(r"[^\s/]+/[^\s/]+", backend.media_type)):
                raise ValueError("Invalid renderer capability declaration")
            if backend.format in mapping:
                raise ValueError(f"Duplicate renderer format: {backend.format}")
            mapping[backend.format] = backend
        self._backends = MappingProxyType(mapping)

    @property
    def formats(self) -> tuple[str, ...]:
        """Expose only genuinely registered capabilities to callers."""
        return tuple(sorted(self._backends))

    def visualize(
        self, request: VisualizationRequest, knowledge: VisualizationKnowledge,
    ) -> dict[str, Any]:
        """Produce a validated result from a complete Turtle and resolved view.

        Args:
            request: Versioned, JSON-compatible request with correlation ID.
            knowledge: Explicit acquired immutable vocabulary and graphic rules.

        Returns:
            A complete success envelope (possibly empty or with local
            warnings), or structured error without a new diagram.

        Raises:
            ValueError: No valid request ID is available for correlation.

        Notes:
            Invalid input, unsupported capability, invalid catalog and
            unrepresentable global projection are distinct failures. Local
            graphical diagnostics do not block a valid model. The service
            does not maintain the last-valid diagram or cancellation state.
        """
        request_id = request.get("requestId") if isinstance(request, dict) else None
        if not isinstance(request_id, str) or not request_id:
            raise ValueError("Visualization request requires a correlation ID")

        revisions: dict[str, str | None] = {
            "source": None, "sourceToken": None, "view": None,
            "knowledge": knowledge.revision, "renderer": None, "options": None,
        }
        diagnostics: list[dict] = []
        statistics: dict[str, int] = {}

        def rejected(code: str, phase: str, error: Exception | str) -> dict:
            """Publish a validated error envelope, never a partial new diagram."""
            return make_result(
                request_id=request_id, revisions=revisions, model=None,
                artifact=None, diagnostics=ordered([*diagnostics, failure(code, phase, error)]),
                statistics=statistics,
            )

        try:
            validate("request", request)
            source, view = request["source"], request["view"]
            render = request["render"]
            revisions["sourceToken"] = source["revision"]
            revisions["source"] = revision({
                "content": source["content"], "baseIri": source["baseIri"],
            })
            revisions["view"] = revision(view)
            backend = self._backends.get(render["format"])
            if backend is None:
                raise ValueError(f"Unregistered renderer: {render['format']}")
            backend.validate_options(deepcopy(render["options"]))
            revisions["renderer"] = revision({
                "format": backend.format, "revision": backend.revision,
            })
        except (ValueError, TypeError) as exc:
            return rejected("VIZ-REQUEST", "request", exc)

        try:
            graph = parse_turtle_text(source["content"], base_iri=source["baseIri"])
        except RdfParseError as exc:
            return rejected("VIZ-PARSE", "acquisition", exc)
        statistics["inputTriples"] = len(graph)

        if not knowledge.catalog.valid:
            diagnostics.extend(catalog_findings(knowledge.catalog, knowledge.catalog.checks))
            return rejected("VIZ-CATALOG", "catalog", "Invalid compiled graphic catalog")

        try:
            result = project_selected(
                graph, knowledge.registry, knowledge.catalog, view,
                projection_modules=knowledge.projection_modules,
            )
        except (SelectionError, RdfQueryError) as exc:
            return rejected("VIZ-SELECTION", "selection", exc)
        except (RuleError, ValueError, KeyError, TypeError) as exc:
            diagnostics.extend(catalog_findings(knowledge.catalog, knowledge.catalog.checks))
            return rejected("VIZ-PROJECTION", "projection", exc)

        diagnostics.extend(catalog_findings(knowledge.catalog, result.rules.checks))
        diagnostics.extend(projection_findings(result.diagnostics, result.selection))
        statistics.update(result.selection.statistics)
        data = result.model.to_dict()
        if not data["iriReferencesResolved"]:
            return rejected("VIZ-PROJECTION", "projection", "Unresolved IRI references")
        statistics.update({
            "visualElements": len(data["elements"]),
            "visualOccurrences": sum(item["individualIri"] is not None
                                     for item in data["elements"].values()),
            "connections": len(data["connections"]),
            "roots": len(data["roots"]),
            "assets": len(data["assets"]),
        })

        try:
            global_label = result.rules.index.global_label
            settings = global_label.get(backend.format)
            if not isinstance(settings, dict):
                raise ValueError(f"Missing presentation declaration for {backend.format}")
            revisions["options"] = revision({
                "settings": settings, "options": render["options"],
                "highlights": request["highlights"],
            })
            # A backend gets only the immutable model and its own presentation
            # settings/options. It cannot change the selected graph or catalog.
            content = backend.render(result.model, deepcopy(settings),
                                     deepcopy(render["options"]))
            if not isinstance(content, str):
                raise ValueError("Renderer must return textual content")
            artifact = RenderedArtifact(backend.format, backend.media_type, content)
            return make_result(
                request_id=request_id, revisions=revisions, model=result.model,
                artifact=artifact, diagnostics=ordered(diagnostics),
                statistics=statistics,
            )
        except Exception as exc:
            # Capability/plugin boundary: a failed renderer must not publish
            # an artifact or silently select a different backend.
            return rejected("VIZ-RENDERING", "rendering", exc)
