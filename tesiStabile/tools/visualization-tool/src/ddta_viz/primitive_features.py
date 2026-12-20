"""Backend-neutral primitive selection from captured declarations (VIS-RULE01).

No dispatch by module, class IRI or projection rule identifier. These helpers
interpret graphical vocabulary already used by the guides; they do not
validate ontology semantics or read source files.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .errors import RuleError


def logical_shape(shape: str) -> str:
    """Map equivalent legacy shape names to the public model vocabulary."""
    return {"ellipse": "capsule", "rounded-rectangle": "capsule"}.get(shape, shape)


def selected_marker(
    record: dict, projections: Mapping[str, dict], attributes: Mapping[str, Any],
    *, normalize=lambda name: name,
) -> dict | None:
    """Resolve an explicitly selected shape, paint and short label.

    The selector is a graphical applicability check, not a semantic
    assertion. A kind-dependent class without a matching declaration has
    no qualified marker: the caller must report rather than guess.
    """
    if record.get("node", {}).get("shape") != "kind-dependent":
        return None
    target = record["target"]
    for rule in projections.values():
        selector = rule.get("selector", {})
        if normalize(rule["target"]) != normalize(target) or not selector:
            continue
        prop = selector.get("datatypeProperty")
        if prop is None:
            continue
        value = attributes.get(normalize(prop))
        if value not in selector.get("allowedValues", []):
            continue
        label_property = rule.get("label", {}).get("textFrom")
        text = attributes.get(normalize(label_property)) if label_property else None
        shape = rule.get("node", {}).get("shape")
        if not isinstance(shape, str) or text is None:
            raise RuleError("Incomplete selected marker declaration")
        return {"shape": logical_shape(shape), "style": dict(rule["style"]),
                "text": str(text), "rule": rule}
    spec = record.get("projection", {})
    name = spec.get("kindProperty")
    value = attributes.get(normalize(name)) if name else None
    marker = spec.get("splitMarker", {}).get("byKind", {}).get(value)
    if marker:
        style = dict(record.get("style", {}))
        style["fill"] = spec["splitMarker"]["background"]
        if "strokePattern" in marker:
            style["strokePattern"] = marker["strokePattern"]
        return {"shape": logical_shape(marker["shape"]), "style": style,
                "text": marker["text"], "rule": record}
    return None


def configure_projections(rules) -> None:
    """Lower declared reusable containment extensions into the local index.

    This operates only on the one-use projection index, after authority
    resolution. No captured source record or ontology is rewritten.
    """
    from copy import deepcopy

    for declaration in rules.projections.values():
        extension = declaration.get("render", {}).get("classStyleExtension")
        if extension:
            target = rules.declared_name(declaration["target"])
            record = rules.classes.get(target)
            if record is None:
                continue
            for key, value in extension.items():
                if key not in ("container", "layout") or not isinstance(value, dict):
                    raise RuleError("Unsupported class-style extension")
                present = record.setdefault(key, {})
                for field, term in value.items():
                    if field in present and present[field] != term:
                        raise RuleError(f"Conflicting class-style extension: {target}/{key}/{field}")
                    present[field] = deepcopy(term)
        projection = declaration.get("projection", {})
        reuse = projection.get("reuseCoreGroupedLayout")
        if not reuse or projection.get("noEdgesForContainment") is not True:
            continue
        if projection.get("renderOnlyDeclaredContracts") is not True:
            raise RuleError("Contract grouping must select declared relations only")
        source = rules.groups.get(rules.declared_name(reuse["subjectClass"]))
        if source is None:
            raise RuleError("Missing referenced grouping declaration")
        matching = [group for group in source["groups"] if group["id"] == reuse["groupId"]]
        if len(matching) != 1:
            raise RuleError("Missing or ambiguous referenced group")
        group = deepcopy(matching[0])
        selection = declaration["selection"]
        roles = projection["roles"]
        group["relations"] = [
            {"property": roles[role], "roleLabel": role,
             "targetClass": selection["contractClass"]}
            for role in projection["layout"]["roleOrder"]
        ]
        target = rules.declared_name(declaration["target"])
        targets = [name for name in rules.classes if rules.semantic_matches([name], target)]
        for name in targets:
            if name in rules.groups:
                raise RuleError(f"Conflicting contextual group: {name}")
            rules.groups[name] = {
                "module": declaration["module"], "record": "projection-rule",
                "id": declaration["id"], "target": name, "subjectClass": name,
                "groups": [deepcopy(group)], "hostContainer": projection["hostContainment"],
                "layout": {"direction": "TB", "groupOrder": [group["id"]],
                           "contractOrder": projection["layout"]["roleOrder"],
                           "contractsSideBySide":
                               projection["layout"]["contractGroupDirection"] == "LR"},
            }


def binary_parts(record, subject, props, matches, attributes, selected) -> dict | None:
    """Resolve the declared two operand roles and non-RDF operator.

    Args:
        record: Captured class-style with container.parts.
        subject: Selected resource.
        props: Existing projection property lookup.
        matches: Existing visual class matching service.
        attributes: Literal attributes of subject.
        selected: Individually representable selected resources.

    Returns:
        Complete ordered parts or None if the selected graph cannot support
        the requested composed graphic. No semantic validation is performed.
    """
    parts = record.get("container", {}).get("parts", {})
    if not parts or not {"left", "right", "operator"} <= parts.keys():
        return None
    operator = parts["operator"]
    value = attributes.get(operator["property"])
    if (len(props(subject, operator["property"])) != 1
            or value not in operator["values"] or operator.get("rdfIndividual") is not False):
        return None
    children = []
    for side in ("left", "right"):
        part = parts[side]
        candidates = props(subject, part["relation"])
        if (len(candidates) != 1 or candidates[0] not in selected
                or not matches(candidates[0], part["renderUsingClass"])):
            return None
        children.append({"relation": part["relation"], "iri": str(candidates[0])})
    return {"children": children, "operator": {
        "text": str(value), "shape": logical_shape(operator["graphic"]),
        "style": {key: operator[key] for key in ("fill", "stroke", "color", "strokeWidth")
                  if key in operator},
    }}
