"""VIS-INT01: editor adapter for the public Turtle visualization service.

Only the source Turtle, resolved view and existing Registry cross the
service boundary. This adapter does not read or select project documents.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import sys
from typing import TYPE_CHECKING, Any

from ddta_yaml import load_yaml

if TYPE_CHECKING:
    from ddta_vocabulary.api import Registry
    from ddta_viz.knowledge import VisualizationKnowledge


class WorkspaceVisualization:
    """Acquire graphical knowledge lazily and retain one successful result.

    Graphical guide acquisition is explicit. Reload invalidates the snapshot
    and result; a new Registry also rebuilds it. Source changes never reload
    guides or the vocabulary. The canonical service validates requests/results.
    """

    def __init__(self, framework: Path) -> None:
        self.framework = framework.resolve()
        source = self.framework / "tools/visualization-tool/src"
        if source.is_dir() and str(source) not in sys.path:
            sys.path.insert(0, str(source))
        self._profile: dict | None = None
        self._presets: dict[str, dict] = {}
        self._registry: Registry | None = None
        self._knowledge: VisualizationKnowledge | None = None
        self._last_key: tuple | None = None
        self._last_result: dict | None = None

    def reload(self) -> None:
        """Invalidate only visualization knowledge and its last result."""
        self._profile = None
        self._presets = {}
        self._registry = None
        self._knowledge = None
        self._last_key = None
        self._last_result = None

    def _local_path(self, relative: object) -> Path:
        """Resolve trusted distribution configuration, not project-sent paths."""
        if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
            raise ValueError("Expected relative visualization profile path")
        path = (self.framework / relative).resolve()
        if not path.is_relative_to(self.framework):
            raise ValueError("Visualization profile path outside framework")
        return path

    def _load_profile(self) -> dict:
        """Read the explicit profile and immutable preset snapshots once."""
        from ddta_viz.presets import load_presets

        if self._profile is not None:
            return self._profile
        path = self.framework / "tools/visualization-tool/config/editor-profile.yaml"
        profile = load_yaml(path.read_text(encoding="utf-8-sig"), key_policy="string",
                            eager=True)
        if (not isinstance(profile, dict) or set(profile) != {
                "schema", "defaultPreset", "presetDirectory", "prefixes", "guides"}
                or profile["schema"] != "ddta-visualization-editor-profile-v1"
                or not isinstance(profile["prefixes"], dict)
                or not isinstance(profile["guides"], dict)
                or not all(isinstance(k, str) and isinstance(v, str)
                           for k, v in profile["prefixes"].items())):
            raise ValueError("Invalid visualization editor profile")
        for spec in profile["guides"].values():
            if (not isinstance(spec, dict) or set(spec) != {"path", "dependencies"}
                    or not isinstance(spec["dependencies"], list)
                    or not all(isinstance(m, str) for m in spec["dependencies"])):
                raise ValueError("Invalid graphics guide declaration")
            self._local_path(spec["path"])
        presets = {item.id: item.to_dict() for item in
                   load_presets(self._local_path(profile["presetDirectory"]))}
        if profile["defaultPreset"] not in presets:
            raise ValueError("Default visualization preset unavailable")
        self._presets = presets
        self._profile = profile
        return profile

    def views(self, params: dict, registry: Registry) -> dict:
        """Describe editable views using the available Registry and rule catalog.

        No semantic inference, Markdown traversal or second vocabulary loader.
        Ambiguous declarations and rdf:type are visible but not editable.
        """
        from rdflib.namespace import RDF
        from ddta_viz.rule_authority import primary_owner
        from ddta_viz.view_selection import resolve_class_filter

        if params != {"contractVersion": 2}:
            raise ValueError("Unsupported visualization views request")
        profile = self._load_profile()
        snapshot = self._capture(registry)
        modules = [{
            "id": module,
            "active": module in registry.active_modules,
            "hasGuide": module in snapshot.projection_modules,
            "classes": [], "properties": [],
        } for module in sorted(registry.documents)]
        by_module = {module["id"]: module for module in modules}
        properties = {"property", "object-property", "datatype-property", "annotation-property"}
        for term in sorted(registry.declarations,
                           key=lambda t: (t.local_name.casefold(), t.iri, t.module)):
            for kind, field, categories in (
                ("class", "classes", {"class"}), ("property", "properties", properties),
            ):
                if not categories.intersection(term.categories):
                    continue
                editable = True
                reason = ""
                try:
                    primary_owner(registry, term.iri, kind)
                    if kind == "property" and term.iri == str(RDF.type):
                        raise ValueError("rdf:type is identity metadata")
                except ValueError as exc:
                    editable, reason = False, str(exc)
                by_module[term.module][field].append({
                    "iri": term.iri, "name": term.local_name,
                    "categories": list(term.categories),
                    "editable": editable, "reason": reason,
                })
        presets = []
        for preset in self._presets.values():
            item = deepcopy(preset)
            item.pop("schema", None)
            try:
                item["classBounds"] = resolve_class_filter(registry, preset["view"]["classes"])
                item["selectionError"] = None
            except ValueError as exc:
                item["classBounds"] = None
                item["selectionError"] = str(exc)
            presets.append(item)
        return {
            "contractVersion": 2,
            "defaultPreset": profile["defaultPreset"],
            "knowledgeRevision": snapshot.revision,
            "presets": presets,
            "modules": modules,
        }

    def _capture(self, registry: Registry) -> VisualizationKnowledge:
        """Compile guides corresponding to available, not only active, OWL."""
        from ddta_viz.graphic_catalog import compile_catalog, GuideSource
        from ddta_viz.knowledge import VisualizationKnowledge

        profile = self._load_profile()
        if self._registry is registry and self._knowledge is not None:
            return self._knowledge
        guides = {module: spec for module, spec in profile["guides"].items()
                  if module in registry.documents}
        if not guides:
            raise ValueError("No graphics guides for the available project vocabulary")
        catalog = compile_catalog(
            registry, [GuideSource(spec["path"], module, self._local_path(spec["path"]))
                       for module, spec in guides.items()],
            prefixes=profile["prefixes"],
            dependencies={module: spec["dependencies"] for module, spec in guides.items()},
        )
        self._knowledge = VisualizationKnowledge(registry, catalog, tuple(guides))
        self._registry = registry
        self._last_key = None
        self._last_result = None
        return self._knowledge

    def render(self, params: dict, registry: Registry) -> dict[str, Any]:
        """Validate an explicit configuration, then render the supplied Turtle.

        A cached success is reused only for identical effective input and
        graphical knowledge. Correlation fields are updated for the caller;
        neither the original result nor the service contract is mutated.
        """
        from ddta_viz.contracts import validate
        from ddta_viz.result import validate_result
        from ddta_viz.service import VisualizationService

        if (set(params) != {"contractVersion", "requestId", "source", "configuration",
                            "knowledgeRevision"} or params["contractVersion"] != 2):
            raise ValueError("Unsupported visualization render request")
        configuration = params["configuration"]
        if not isinstance(configuration, dict) or set(configuration) != {"view", "render"}:
            raise ValueError("Expected complete view and render configuration")
        snapshot = self._capture(registry)
        if params["knowledgeRevision"] != snapshot.revision:
            raise ValueError("Visualization knowledge changed; reload the available views")
        request = {
            "schema": "ddta-visualization-request-v2",
            "requestId": params["requestId"], "source": params["source"],
            "view": configuration["view"], "render": configuration["render"],
            "highlights": [],
        }
        validate("request", request)
        source = request["source"]
        key = (source["content"], source["baseIri"],
               json.dumps(configuration, sort_keys=True, separators=(",", ":"), ensure_ascii=False),
               snapshot.revision)
        if key == self._last_key and self._last_result is not None:
            result = deepcopy(self._last_result)
            result["requestId"] = request["requestId"]
            result["revisions"]["sourceToken"] = source["revision"]
            validate_result(result)
            return result
        result = VisualizationService().visualize(request, snapshot)
        if result["status"] == "success":
            self._last_key = key
            self._last_result = deepcopy(result)
        return result
