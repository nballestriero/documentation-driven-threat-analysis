"""Build CORE graphic primitives from the qualified projection (VIS-IR01/03).

This is the migration boundary from the current internal IR, not a second
RDF engine. All occurrence selection is delegated to the G2B.1A planner.
No Mermaid notation, HTML label templates or backend settings enter the
public model. The adapter interprets existing rule vocabulary only.
"""
from __future__ import annotations

from hashlib import sha256
from typing import Any, TYPE_CHECKING

from .appearance import plan_appearance
from .errors import RuleError
from .graphic_model import GraphicModel
from .layout_plan import bind_edges, container_id, id_for
from .primitive_features import logical_shape

if TYPE_CHECKING:
    from .catalog import Catalog

TRANSPARENT = {"fill": "transparent", "stroke": "transparent", "strokeWidth": 0}
STYLE_FIELDS = ("fill", "stroke", "color", "strokeWidth", "cornerRadius",
                "strokePattern", "dashArray")


def _style(record: dict[str, Any]) -> dict[str, Any]:
    """Retain supported logical paint fields, never backend directives."""
    return {key: record[key] for key in STYLE_FIELDS if key in record
            # The capsule's intrinsic shape expresses declared full rounding;
            # it is not a numeric CSS radius.
            and not (key == "cornerRadius" and record[key] == "full")}


def _text(text: str) -> dict[str, Any]:
    """A plain presentation label with no independent RDF identity."""
    return {"kind": "text", "text": text, "asset": None, "assetSize": None}


def _segment(source: str, target: str, directed: bool,
             style: dict[str, Any] | None = None,
             label: str | None = None) -> dict[str, Any]:
    """Declare one continuous visual segment, not a new RDF relation."""
    return {"source": source, "target": target, "directed": directed,
            "style": _style(style or {}), "label": label}


def _projection_style(edge: dict[str, Any]) -> dict[str, Any]:
    """Resolve the approved role-based projection's declared appearance."""
    rule = edge["rule"]
    role_key = edge.get("renderRole")
    if role_key not in ("inputEdge", "outputEdge"):
        raise RuleError("Projected relation missing declared graphical role")
    role = rule.get(role_key)
    if not isinstance(role, dict) or role.get("label") != edge.get("label"):
        raise RuleError("Projected relation label differs from declared role")
    if role.get("direction") != "forward":
        raise RuleError("Unsupported declared projection direction")
    label = rule.get("labelStyle")
    required = ("fill", "stroke", "color", "strokeWidth", "cornerRadius")
    if (not isinstance(label, dict) or
            label.get("representation") != "rounded-inline-node" or
            label.get("shape") != "rounded" or
            any(key not in label for key in required)):
        raise RuleError("Incomplete rounded projected label declaration")
    return {"label": dict(label, text=edge["label"]),
            "line": rule.get("line", {})}


class _Builder:
    """One-use assembler; mutable only until the snapshot is published."""

    def __init__(self, ir: dict[str, Any], rules: Catalog) -> None:
        self.rules = rules
        self.iris = ir.get("termIris", {})
        self.references_resolved = True
        self.appearances = plan_appearance(ir, rules)
        self.buckets = bind_edges(ir)
        self.elements: dict[str, Any] = {}
        self.assets: dict[str, Any] = {}
        self.connections: list[dict[str, Any]] = []
        self.member_markers: dict[tuple[str, str], str] = {}

    def rule_ref(self, record: dict[str, Any]) -> dict[str, Any] | None:
        """Retain declaring rule coordinates; never assign fictitious origins."""
        kind = record.get("record")
        if not kind or not record.get("module"):
            return None
        key = (record.get("id") or record.get("target")
               or record.get("subjectClass") or "global")
        return {"module": record["module"], "kind": kind, "key": key,
                "targetIri": self.iris.get(key)}

    def relation(self, subject: str, predicate: str, object_: str,
                 rule: dict[str, Any] | None, *, projected: bool = False
                 ) -> dict[str, Any]:
        """IRI-only relation references present in the legacy IR.

        Older characterization fixtures do not carry the full predicate
        mapping; retain the display name but leave the IRI unresolved.
        Never expand an unknown prefix by guessing.
        """
        resolved = self.iris.get(predicate)
        self.references_resolved &= resolved is not None
        return {"kind": "projection" if projected else "direct",
                "subject": subject, "predicate": resolved,
                "predicateText": predicate, "object": object_, "rule": rule}

    def asset(self, record: dict[str, Any], path: str | None) -> str | None:
        """Acquire the already-declared legacy asset, then detach from files."""
        if not path:
            return None
        content = self.rules.asset_content(record, path)
        digest = sha256(content.encode("utf-8")).hexdigest()
        entry = self.assets.setdefault(digest, {
            "sha256": digest, "mediaType": "image/svg+xml",
            "content": content, "origins": [],
        })
        origin = {"module": self.rules.asset_module(record, path), "source": path}
        if origin not in entry["origins"]:
            entry["origins"].append(origin)
        return digest

    def element(self, identifier: str, kind: str, *, label: dict[str, Any],
                style: dict[str, Any], children: list[str] | None = None,
                direction: str | None = None, shape: str | None = None,
                asset: str | None = None, height: int | None = None,
                individual: str | None = None, types: list[str] | None = None,
                rule: dict[str, Any] | None = None) -> str:
        """Register a node exactly once; separately retain its RDF reference."""
        if identifier in self.elements:
            raise RuleError(f"Duplicate graphical occurrence: {identifier}")
        self.elements[identifier] = {
            "kind": kind, "label": label, "style": _style(style),
            "children": children or [], "direction": direction,
            "shape": shape, "asset": asset, "height": height,
            "individualIri": individual, "typeIris": types or [],
            "rule": rule,
        }
        return identifier

    def connection(self, scope: str | None, source: str, target: str,
                   segments: list[dict[str, Any]], *,
                   evidence: dict[str, Any] | None = None,
                   decorations: list[str] | None = None,
                   symbol: str | None = None) -> None:
        """Store related visual segments under a single logical identity."""
        marker = "relation" if evidence else "layout"
        identity = id_for([marker, scope, source, target, evidence, decorations,
                           symbol, segments])
        self.connections.append({
            "id": identity, "kind": marker, "scope": scope, "source": source,
            "target": target, "segments": segments, "rdfReference": evidence,
            "decorations": decorations or [], "symbol": symbol,
        })

    def layout_link(self, scope: str, source: str, target: str) -> None:
        """Invisible relative order; must not acquire semantic evidence."""
        self.connection(scope, source, target, [_segment(source, target, False)])

    def label(self, item: dict[str, Any], record: dict[str, Any]) -> dict[str, Any]:
        """Resolve identity, role, declared cardinality and inline references."""
        details: list[str] = list(item.get("compoundDetails", []))
        attributes = item.get("attributes", {})
        if record.get("label", {}).get("showDeclaredCardinality"):
            mi = next((v for k, v in attributes.items() if k.endswith(":minOccurs")), None)
            ma = next((v for k, v in attributes.items() if k.endswith(":maxOccurs")), None)
            if mi is not None and ma is not None:
                details.append(f"{mi}..{ma}")
            elif mi is not None:
                details.append(f"min: {mi}")
            elif ma is not None:
                details.append(f"max: {ma}")
        label_spec = record.get("label", {})
        for field in [*label_spec.get("compactFields", []),
                      *label_spec.get("optionalDetails", [])]:
            normalized = self.rules.declared_name(field)
            if normalized in attributes:
                details.append(f"{field.split(':')[-1]}: {attributes[normalized]}")
        references = []
        entries = item.get("inlineReferences", [])
        for predicate in sorted({entry["predicate"] for entry in entries}):
            rule = self.rules.relations[predicate]
            spec = rule["representation"]
            references.append({
                "text": spec["label"], "labelColor": spec["labelColor"],
                "style": _style(spec), "values": [{
                    "text": entry["display"], "iri": entry["iri"],
                    "rdfReference": self.relation(
                        item["iri"], predicate, entry["iri"], self.rule_ref(rule)
                    ),
                } for entry in sorted(
                    (x for x in entries if x["predicate"] == predicate),
                    key=lambda x: x["iri"]
                )],
            })
        context = item.get("contextPresentation")
        if context:
            spec = context["spec"]
            if spec.get("icon"):
                icon = self.asset(context["rule"], spec["icon"])
            elif spec.get("useCoreSpecializationIconWhenPresent"):
                icon = self.asset(record, record.get("icon", {}).get("source"))
            else:
                icon = None
        else:
            icon = self.asset(record, record.get("icon", {}).get("source"))
        if icon is None and item.get("children") and record.get("container", {}).get("icon"):
            key = record["container"]["icon"]
            for group in self.rules.groups.values():
                spec = group.get("icons", {}).get(key)
                if spec and spec.get("svg"):
                    icon = self.asset(group, spec["svg"])
                    break
        label = {"kind": "identity", "name": item["name"],
                "typeText": context["spec"]["rdfClass"] if context else record.get("displayType", item["rdfType"]),
                "role": item.get("role"), "details": details,
                "references": references, "asset": icon,
                "assetSize": record.get("icon", {}).get("heightPx", 27) if icon else None}
        if item.get("marker") and not item.get("children") and not context:
            label["displayText"] = item["marker"]["text"]
        return label

    def individual(self, item: dict[str, Any]) -> str:
        """Resolve an RDF occurrence as either a leaf or a container."""
        identifier = item["occurrence"]
        rule = self.rules.classes[item["rdfType"]]
        plan = self.appearances[identifier]
        children = [self.visit(child) for child in item.get("children", [])]
        declared_types = item.get("types", [])
        self.references_resolved &= bool(declared_types) and all(
            t in self.iris for t in declared_types
        )
        if item.get("binaryParts"):
            if len(children) != 2:
                raise RuleError("Binary parts require two declared occurrences")
            operator = item["binaryParts"]["operator"]
            symbol = self.element(
                id_for([identifier, "operator"]), "label", label=_text(operator["text"]),
                style=operator["style"], shape=operator["shape"], rule=self.rule_ref(rule),
            )
            children.insert(1, symbol)
            self.layout_link(identifier, children[0], symbol)
            self.layout_link(identifier, symbol, children[2])
        if item.get("memberMarkerPredicate"):
            marker = item["marker"]
            marker_id = self.element(
                id_for([identifier, "participant-marker"]), "label",
                label=_text(marker["text"]), style=marker["style"],
                shape=marker["shape"], rule=self.rule_ref(rule),
            )
            children.insert(0, marker_id)
            self.member_markers[(identifier, item["memberMarkerPredicate"])] = marker_id
        grouped = self.rules.group_rule(item["rdfType"]) or {}
        if (children and rule.get("container", {}).get("renderer") != "mermaid-subgraph"
                and grouped.get("hostContainer") != "step-subgraph"
                and not item.get("compoundContainer")):
            raise RuleError(f"Undefined legacy container for {item['rdfType']}")
        self.element(
            identifier, "container" if children else "node",
            label=self.label(item, rule), style=plan.style, children=children,
            direction=plan.direction if children else None,
            shape=None if children else item.get("contextPresentation", {}).get("spec", {}).get(
                "shape", item.get("marker", {}).get("shape", rule.get("node", {}).get("shape", "rounded"))),
            individual=item["iri"],
            types=sorted({self.iris[t] for t in item.get("types", []) if t in self.iris}),
            rule=self.rule_ref(item.get("contextPresentation", {}).get("rule",
                item.get("marker", {}).get("rule", rule) if not children else rule)),
        )
        self.emit_bucket(identifier)
        return identifier

    def group(self, item: dict[str, Any]) -> str:
        """Resolve generic graphical grouping and optional bottom caption."""
        identifier = container_id(item)
        rule = self.rules.groups.get(item.get("groupRuleClass"), {})
        caption = rule.get("layout", {}).get("resourceGroupCaption", {})
        bottom = bool(item.get("iconKey") and caption.get("position") == "bottom")
        children = [self.visit(child) for child in item.get("children", [])]
        if bottom:
            icon = self.asset(rule, rule.get("icons", {}).get(item["iconKey"], {}).get("svg"))
            label = dict(_text(item.get("label", "")), asset=icon,
                         assetSize=32 if icon else None)
            cap = self.element(id_for(["caption", identifier]), "label",
                               label=label, style=TRANSPARENT, shape="rectangle")
            if item.get("children"):
                last = item["children"][-1].get("occurrence")
                if last:
                    self.layout_link(identifier, last, cap)
            children.append(cap)
        plan = self.appearances[identifier]
        self.element(identifier, "group",
                     label=_text(" " if bottom else item.get("label", "")),
                     style=plan.style, direction=plan.direction, children=children,
                     rule=self.rule_ref(rule))
        self.emit_bucket(identifier)
        return identifier

    def realization(self, item: dict[str, Any]) -> str:
        """Lower a declared relation wrapper to ordinary groups and symbols."""
        rule = item["rule"]
        process, function = item["process"], item["function"]
        key = [process["iri"], function["iri"], rule["target"]]
        identifier = container_id(item)
        layout = rule.get("layout", {})
        symbol_group = id_for(["realization-symbol-group", *key])
        icon = self.asset(rule, rule["representation"].get("symbolSource"))
        if not icon:
            raise RuleError("Declared realization symbol missing")
        function_id = self.visit(function)
        symbol_id = self.element(id_for(["realization-icon", *key]), "symbol",
                                 label=_text(""), style=TRANSPARENT,
                                 asset=icon, height=42)
        children = [symbol_id]
        caption = rule.get("label", {})
        if caption.get("text"):
            cap = self.element(
                id_for(["realization-caption", *key]), "label",
                label=_text(caption["text"]), shape="capsule",
                style={"fill": caption.get("fill", "#FFFFFF"),
                       "stroke": "transparent", "strokeWidth": 0,
                       "color": caption.get("color", "#7B8794")},
            )
            children.append(cap)
            self.layout_link(symbol_group, symbol_id, cap)
        self.element(symbol_group, "group", label=_text(" "), style=TRANSPARENT,
                     direction="TB", children=children)
        process_id = self.visit(process)
        below = layout.get("subjectBelowObject")
        first, last = (function_id, process_id) if below else (process_id, function_id)
        self.layout_link(identifier, first, symbol_group)
        self.layout_link(identifier, symbol_group, last)
        self.connection(
            identifier, process_id, function_id, [], symbol=symbol_id,
            evidence=self.relation(process["iri"], rule["target"], function["iri"],
                                   self.rule_ref(rule)),
        )
        style = layout.get("graphicalContainerStyle", TRANSPARENT)
        if not isinstance(style, dict):
            raise RuleError("Invalid graphical container style")
        self.element(identifier, "group", label=_text(" "), style=style,
                     direction="TB" if below else item.get("direction", "BT"),
                     children=[function_id, symbol_group, process_id],
                     rule=self.rule_ref(rule))
        self.emit_bucket(identifier)
        return identifier

    def visit(self, item: dict[str, Any]) -> str:
        """Use the declared legacy item kind, not ontology module names."""
        kind = item["kind"]
        if kind == "individual":
            return self.individual(item)
        if kind == "group":
            return self.group(item)
        if kind == "realization-layout":
            return self.realization(item)
        raise RuleError(f"Unsupported graphical projection item: {kind}")

    def edge(self, scope: str | None, edge: dict[str, Any],
             source: str, target: str) -> None:
        """Lower a relation to a chain of declared graphical primitives."""
        rule = edge["rule"]
        projected = edge["kind"] == "projection-edge"
        ref = self.rule_ref(rule)
        if projected:
            if edge.get("projectionRule") and edge.get("projectionModule"):
                ref = {"module": edge["projectionModule"],
                       "kind": "projection-rule", "key": edge["projectionRule"],
                       "targetIri": None}
            rule = _projection_style(edge)
        evidence = self.relation(edge["rdfSubject"], edge["predicate"],
                                 edge["rdfObject"], ref, projected=projected or edge.get("projectedReference", False))
        source = self.member_markers.get((source, edge["predicate"]), source)
        label = rule.get("label", {})
        representation = rule.get("representation", {})
        line = rule.get("line") if isinstance(rule.get("line"), dict) else representation
        if representation.get("emitMermaidLinkStyle") is False:
            line = {}
        if edge["kind"] == "derived-start-marker":
            if (representation.get("renderStartMarker") is not True
                    or representation.get("markerIsRdfIndividual") is not False
                    or representation.get("direction") != "marker-to-selected-object"):
                raise RuleError("Invalid declared start marker")
            if scope != source or source not in self.elements:
                raise RuleError("Start marker has no selected owning graphical container")
            marker = self.element(
                id_for([source, target, edge["predicate"], "start"]), "label",
                label=_text(representation["markerLabel"]),
                style={"fill": representation["markerFill"],
                       "stroke": representation["markerStroke"],
                       "color": representation["markerColor"]},
                shape=logical_shape(representation["markerShape"]),
                rule=ref,
            )
            self.elements[source]["children"].insert(0, marker)
            self.connection(scope, marker, target, [_segment(marker, target, True)],
                            evidence=evidence)
        elif edge["kind"] == "semantic-relation-with-visual-symbol":
            asset = self.asset(rule, representation.get("symbolSource"))
            if not asset:
                raise RuleError("Declared relation symbol missing")
            symbol = self.element(
                id_for([source, target, rule.get("target"), "symbol"]), "symbol",
                label=_text(""), style=TRANSPARENT, asset=asset, height=27
            )
            text = label.get("text", "")
            mid = self.element(
                id_for([source, target, text, "label"]), "label", label=_text(text),
                shape="capsule", style={"fill": label.get("fill", "#FFFFFF"),
                                       "color": label.get("color", "#7B8794"),
                                       "stroke": label.get("color", "#7B8794"),
                                       "strokeWidth": 0.5}
            )
            self.connection(scope, source, target, [
                _segment(target, mid, False), _segment(mid, symbol, False),
                _segment(symbol, source, False),
            ], evidence=evidence, decorations=[symbol, mid])
        elif (label.get("representation") in ("rounded-inline-node", "ellipse-inline-node") or
              representation.get("renderer") == "mermaid-intermediate-label-node"):
            text = edge.get("label") if projected else label.get("text", "")
            mid = self.element(
                id_for([source, target, rule.get("target"), text, "intermediate"]),
                "label", label=_text(text), style=label, shape="capsule"
            )
            def directed(segment: str) -> bool:
                """Only declared directed or undirected edge segments."""
                if segment not in ("---", "-->", "-.->"):
                    raise RuleError(f"Unsupported edge segment: {segment}")
                return segment != "---"

            self.connection(scope, source, target, [
                _segment(source, mid, directed(representation.get("sourceSegment", "---")), line),
                _segment(mid, target, directed(representation.get("targetSegment", "-->")), line),
            ], evidence=evidence, decorations=[mid])
        else:
            self.connection(scope, source, target, [
                _segment(source, target, True, line, label.get("text"))
            ], evidence=evidence)

    def emit_bucket(self, scope: str | None) -> None:
        """Resolve connections in the already selected presentation scope."""
        for edge, source, target in self.buckets.pop(scope, []):
            self.edge(scope, edge, source, target)


def build_graphic_model(ir: dict[str, Any], rules: Catalog) -> GraphicModel:
    """Freeze a backend-neutral graphical model from an existing projection.

    Args:
        ir: Qualified internal IR, including effective IRI bindings when
            available. No RDF inference or graph selection is performed.
        rules: Existing compiled graphical rule catalog and asset source.

    Returns:
        Validated snapshot of elements, ordered containment and connections.

    Raises:
        RuleError: Invalid or unsupported graphical structure or declaration.
    """
    if ir.get("schema") != "ddta-graph-ir-v2":
        raise RuleError("Expected ddta-graph-ir-v2 at the migration boundary")
    builder = _Builder(ir, rules)
    roots = [builder.visit(item) for item in ir.get("roots", [])]
    builder.emit_bucket(None)
    if builder.buckets:
        raise RuleError("Unresolved connection scope")
    for asset in builder.assets.values():
        asset["origins"].sort(key=lambda entry: (entry["module"], entry["source"]))
    return GraphicModel.from_dict({
        "schema": "ddta-graphic-model-v2", "direction": "TB",
        "roots": roots, "elements": builder.elements,
        "assets": builder.assets, "connections": builder.connections,
        "iriReferencesResolved": builder.references_resolved,
    })
