"""Plan selected compound regions from declared graphical roles (VIS-IR01).

The ordinary projector already resolves containment and RDF identities.
This pass rearranges only graphical occurrences among declared siblings.
It never inserts RDF triples, infers a successor or validates execution.
"""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from hashlib import sha256
from typing import Any

from rdflib import Graph, URIRef

from .layout_plan import container_id

Item = dict[str, Any]
_CLEAR = {"fill": "transparent", "stroke": "transparent", "strokeWidth": 0}


class CompoundLayout:
    """One-use planner for binary branches, participant rows and local roles."""

    def __init__(self, graph: Graph, rules, roots: list[Item], diagnostics: list[dict],
                 omitted_roles: frozenset[tuple[str, str]] = frozenset()):
        self.graph = graph
        self.rules = rules
        self.roots = roots
        self.diagnostics = diagnostics
        self.edges: list[dict] = []
        self.claimed: set[str] = set()
        self.guards: dict[str, Item] = {}
        self.changed = False
        self.omitted_roles = omitted_roles
        self.omitted_members: set[tuple[str, str]] = set()
        self.member_scopes: set[tuple[str, str]] = set()

    def objects(self, individual: str, predicate: str) -> list[str]:
        """Read selected assertions only, in deterministic IRI order."""
        prop = self.rules.term_iri(self.graph, predicate)
        return sorted(str(value) for value in self.graph.objects(URIRef(individual), prop)
                      if isinstance(value, URIRef))

    def warn(self, item: Item, message: str) -> None:
        """A missing selected role is a local graphical warning."""
        self.diagnostics.append({"code": "VIZ-COMPOUND-NOT-REPRESENTABLE",
                                 "severity": "warning", "individual": item["iri"],
                                 "message": message})

    @staticmethod
    def group(key: str, children: list[Item], direction: str,
              style: dict) -> Item:
        """A layout-only group has no RDF identity."""
        return {"kind": "group", "key": key, "label": " ", "children": children,
                "direction": direction, "styleRef": dict(style)}

    def find_guard(self, iri: str, expected: str) -> Item | None:
        """Take an independent condition occurrence, retaining shared identity."""
        if iri not in self.guards:
            for index, item in enumerate(self.roots):
                if (item.get("iri") == iri and item.get("binaryParts")
                        and item.get("rdfType") == expected):
                    self.guards[iri] = self.roots.pop(index)
                    break
        return self.guards.get(iri)

    def clone(self, item: Item, context: str) -> Item:
        """Distinguish another graphical occurrence of the same asserted IRI."""
        copy = deepcopy(item)

        def renew(node: Item) -> None:
            if node.get("kind") == "individual":
                node["occurrence"] = "O_" + sha256(
                    (node["occurrence"] + "|" + context).encode("utf-8")
                ).hexdigest()[:14]
            for child in node.get("children", []):
                renew(child)

        renew(copy)
        return copy

    def nested_contracts(self, control: Item, guard: Item) -> None:
        """Resolve the selected unique contract path, not runtime data flow."""
        for declaration in self.rules.projections.values():
            config = declaration.get("selection", {})
            projection = declaration.get("projection", {})
            if ("controlContractRelation" not in config
                    or projection.get("hostContainment") != "operand-subgraph"):
                continue
            mode = projection.get("modes", {}).get("compact", {})
            if mode.get("kind") != "nested-input-contract":
                continue
            reference = config["sourceRelation"]
            role = projection["role"]
            nested: set[str] = set()
            available = {child["iri"]: child
                         for group in control["children"] if group.get("kind") == "group"
                         for child in group["children"] if child.get("role") == role}
            for operand in guard["children"]:
                if operand.get("rdfType") != self.rules.declared_name(declaration["target"]):
                    continue
                elements = self.objects(operand["iri"], reference)
                if not elements:
                    continue
                if len(elements) != 1:
                    self.warn(operand, "Ambiguous selected operand reference")
                    continue
                hits = [contract for contract in self.objects(control["iri"], config["controlContractRelation"])
                        if contract in available and elements[0] in
                        self.objects(contract, config["contractElementRelation"])]
                if len(hits) != 1:
                    self.warn(operand, "No unique selected control input contract")
                    continue
                contract = hits[0]
                occurrence = self.clone(available[contract], operand["occurrence"])
                if mode.get("contractElementPresentation") == "suppress":
                    occurrence["children"] = []
                operand["children"].append(occurrence)
                operand["compoundContainer"] = True
                operand["compoundDirection"] = "TB"
                nested.add(contract)
                self.claimed.add(reference)
            policy = projection.get("duplicateControlContractPresentation", {})
            if (nested and policy.get("action") == "suppress-control-contract-copy"
                    and policy.get("scope") == "same-control"):
                for group in control["children"]:
                    if group.get("kind") == "group":
                        group["children"] = [child for child in group["children"]
                                             if not (child.get("role") == role
                                                     and child.get("iri") in nested)]
                control["children"] = [item for item in control["children"]
                                       if item.get("children") or item.get("kind") != "group"]

    def branch_rule(self, item: Item) -> dict | None:
        """Find the declared conditional projection applicable to this class."""
        class_rule = self.rules.classes[item["rdfType"]]
        prop = class_rule.get("projection", {}).get("kindProperty")
        if not prop:
            return None
        kind = item.get("attributes", {}).get(prop)
        for rule in self.rules.projections.values():
            spec = rule.get("selection", {})
            if (self.rules.declared_name(rule["target"]) == item["rdfType"]
                    and spec.get("controlKind") == kind
                    and rule.get("projection", {}).get("controlNodeRdfIdentity") == "xor-region-header"):
                return rule
        return None

    def branch_sets(self, item: Item, rule: dict,
                    siblings: dict[str, Item]) -> tuple[list[str], list[list[str]]] | None:
        """Compute only explicit branch-local paths; shared joins stay outside."""
        cfg = rule["selection"]
        starts = [self.objects(item["iri"], cfg[key])
                  for key in ("trueRelation", "falseRelation")]
        if (any(len(values) != 1 for values in starts)
                or starts[0] == starts[1]
                or any(values[0] not in siblings for values in starts)):
            return None
        edges = [rule["projection"]["nestedBranchFlow"]["relation"],
                 cfg["trueRelation"], cfg["falseRelation"]]
        branches = []
        for values in starts:
            pending = deque(values)
            seen = set()
            ordered = []
            while pending:
                current = pending.popleft()
                if current in seen or current not in siblings or current == item["iri"]:
                    continue
                seen.add(current)
                ordered.append(current)
                for predicate in edges:
                    pending.extend(self.objects(current, predicate))
            branches.append(ordered)
        overlap = set(branches[0]) & set(branches[1])
        branches = [[iri for iri in branch if iri not in overlap] for branch in branches]
        if any(not branch or branch[0] != start[0] for branch, start in zip(branches, starts)):
            return None
        return [values[0] for values in starts], branches

    def region_style(self, class_rule: dict,
                     *, concurrent: bool) -> tuple[dict, dict, dict]:
        """Use declared regional and row presentation, no module dispatch."""
        projection = class_rule["projection"]
        region = projection["branchRegion"]
        paint = dict(class_rule.get("style", {}))
        paint.update({key: region[key] for key in ("fill", "stroke", "strokePattern")
                      if key in region})
        branch_style = dict(paint)
        branch_style["strokePattern"] = region[
            "concurrentBranchStrokePattern" if concurrent else "xorBranchStrokePattern"]
        return paint, branch_style, region["branchRow"]

    def binary(self, item: Item, rule: dict, siblings: dict[str, Item]) -> set[str]:
        """Move selected exclusive branches and one visible selected condition."""
        cfg = rule["selection"]
        projection = rule["projection"]
        guards = self.objects(item["iri"], cfg["conditionRelation"])
        plan = self.branch_sets(item, rule, siblings)
        if len(guards) != 1 or plan is None:
            self.warn(item, "Selected binary branches or condition are incomplete")
            return set()
        guard_template = self.find_guard(guards[0], self.rules.declared_name(cfg["conditionClass"]))
        if (guard_template is None
                or guard_template["rdfType"] != self.rules.declared_name(cfg["conditionClass"])):
            self.warn(item, "Selected condition is not representable")
            return set()
        guard = self.clone(guard_template, item["occurrence"])
        self.nested_contracts(item, guard)
        class_rule = self.rules.classes[item["rdfType"]]
        paint, branch_style, row = self.region_style(class_rule, concurrent=False)
        starts, branches = plan
        child_groups = [self.group(item["occurrence"] + ":branch:" + str(index),
                                   [siblings[iri] for iri in children],
                                   row["childrenDirection"], branch_style)
                        for index, children in enumerate(branches)]
        item["children"] = [guard, *item["children"],
                            self.group(item["occurrence"] + ":branches", child_groups,
                                       row["direction"], _CLEAR)]
        item["compoundContainer"] = True
        item["compoundDirection"] = class_rule["projection"]["branchRegion"]["layoutDirection"]
        item["compoundStyle"] = paint
        item["suppressMarker"] = True
        for key, color, target in zip(("trueRelation", "falseRelation"),
                                      ("positiveColor", "negativeColor"), starts):
            predicate = cfg[key]
            self.edges.append({"kind": "directed-edge", "predicate": predicate,
                               "rdfSubject": item["iri"], "rdfObject": target,
                               "source": guard["iri"], "target": target,
                               "sourceOccurrence": guard["occurrence"],
                               "targetOccurrence": siblings[target]["occurrence"],
                               "projectedReference": True,
                               "rule": {"record": rule["record"], "module": rule["module"],
                                        "id": rule["id"], "target": rule["target"],
                                        "representation": {"type": "directed-edge",
                                                           "stroke": projection[color]},
                                        "label": {}}})
            self.claimed.add(predicate)
        self.claimed.add(cfg["conditionRelation"])
        self.changed = True
        return {iri for branch in branches for iri in branch}

    def concurrent(self, item: Item, siblings: dict[str, Item]) -> set[str]:
        """Present explicitly selected participants, without inferred control flow."""
        rule = self.rules.classes[item["rdfType"]]
        cfg = rule.get("projection", {}).get("concurrentComposition")
        marker = item.get("marker", {})
        if not cfg or marker.get("shape") != "circle":
            return set()
        relation = cfg["participantRelation"]
        members = self.objects(item["iri"], relation)
        membership = (item["iri"], relation)
        if membership in self.omitted_roles or (members and (
                len(members) < 2 or any(value not in siblings or value == item["iri"] for value in members))):
            self.warn(item, "Selected participant row is incomplete")
            self.omitted_members.add(membership)
            return set()
        if not members:
            return set()
        attributes = item["attributes"]
        policy = attributes.get(cfg["joinPolicyProperty"])
        fmt = cfg["label"].get(policy)
        if not isinstance(fmt, str):
            self.warn(item, "Selected participant completion label is unavailable")
            return set()
        count = attributes.get(cfg["requiredCountProperty"])
        if "{requiredCount}" in fmt and (not isinstance(count, int) or count > len(members)):
            self.warn(item, "Selected completion count is unavailable")
            return set()
        text = fmt.format(requiredCount=count, participantCount=len(members))
        if cfg["label"].get("showCompletionCriterion"):
            value = attributes.get(cfg["completionCriterionProperty"])
            if value is None:
                self.warn(item, "Selected completion criterion is unavailable")
                return set()
            text += " · " + str(value)
        paint, branch_style, row = self.region_style(rule, concurrent=True)
        branches = [self.group(item["occurrence"] + ":member:" + value,
                               [siblings[value]], row["childrenDirection"], branch_style)
                    for value in members]
        item["children"].append(self.group(item["occurrence"] + ":participants", branches,
                                           row["direction"], _CLEAR))
        item["compoundContainer"] = True
        item["compoundDirection"] = rule["projection"]["branchRegion"]["layoutDirection"]
        item["compoundStyle"] = paint
        item["compoundDetails"] = [text]
        item["memberMarkerPredicate"] = relation
        self.member_scopes.add(membership)
        self.changed = True
        return set(members)

    def arrange(self, items: list[Item]) -> None:
        """Move compound branches in depth order, preserving unrelated roots."""
        siblings = {item["iri"]: item for item in items if item.get("kind") == "individual"}
        order = []
        for item in siblings.values():
            rule = self.branch_rule(item)
            plan = self.branch_sets(item, rule, siblings) if rule else None
            order.append((-(sum(map(len, plan[1])) if plan else 0), item["iri"], rule))
        for _, name, rule in sorted(order, key=lambda row: row[:2]):
            if name not in siblings:
                continue
            item = siblings[name]
            removed = self.binary(item, rule, siblings) if rule else self.concurrent(item, siblings)
            if removed:
                items[:] = [child for child in items if child.get("iri") not in removed]
                for iri in removed:
                    siblings.pop(iri, None)
        for item in list(items):
            if item.get("children"):
                self.arrange(item["children"])

    def run(self) -> None:
        """Arrange children of the selected root tree."""
        # Iterate a copy because a condition root can move into a control.
        for root in list(self.roots):
            if root.get("children"):
                self.arrange(root["children"])


def reindex_occurrences(roots: list[Item]) -> dict[str, list[dict]]:
    """Rebuild graphical occurrence paths after the explicit layout planning."""
    result: dict[str, list[dict]] = {}

    def visit(items: list[Item], path: tuple[str, ...]) -> None:
        for item in items:
            identifier = container_id(item)
            if item["kind"] == "individual":
                result.setdefault(item["iri"], []).append(
                    {"id": identifier, "path": list(path), "role": item.get("role"),
                     "contextual": bool(item.get("contextPresentation"))})
            visit(item.get("children", []), (*path, identifier))

    visit(roots, ())
    return result
