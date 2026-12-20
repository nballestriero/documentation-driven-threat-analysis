"""Declared contextual object presentations, separate from primary class styles."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
from typing import Any

from rdflib import Graph, RDF, RDFS, URIRef

Item = dict[str, Any]


def display_name(graph: Graph, individual: str, fallback: str) -> str:
    """Match the historical label preference without selecting ambiguous labels."""
    values: dict[str, set[str]] = defaultdict(set)
    for label in graph.objects(URIRef(individual), RDFS.label):
        values[(getattr(label, "language", None) or "").lower()].add(str(label))
    if any(len(group) > 1 for group in values.values()):
        return fallback
    for language in ("it", "", "en", *sorted(values)):
        if values.get(language):
            return next(iter(values[language]))
    return fallback


def arrange_contexts(graph: Graph, rules, roots: list[Item], diagnostics: list[dict]) -> list[dict]:
    """Build per-edge local occurrences using declared object presentations.

    Preserve independently attached CORE occurrences. Only an unconnected
    root whose entire semantic attachment is a contextual reference is
    replaced by its contextual copies. No source assertions are removed.
    """
    relations = {name: rule for name, rule in rules.relations.items()
                 if rule.get("objectPresentation") and rule["representation"].get("drawEdge")}
    if not relations:
        return []
    contexts = {rules.term_iri(graph, name) for name in relations}
    templates: dict[str, list[Item]] = defaultdict(list)

    def capture(items: list[Item]) -> None:
        for node in items:
            if node.get("kind") == "individual":
                templates[node["iri"]].append(node)
            capture(node.get("children", []))

    capture(roots)
    edges = []
    replaced: set[str] = set()

    def arrange(items: list[Item]) -> None:
        for index, node in enumerate(list(items)):
            arrange(node.get("children", []))
            if node.get("kind") != "individual":
                continue
            children = []
            for name, rule in sorted(relations.items()):
                predicate = rules.term_iri(graph, name)
                spec = rule["objectPresentation"]
                for target in sorted(set(graph.objects(URIRef(node["iri"]), predicate)), key=str):
                    found = templates.get(str(target), [])
                    if not found or not any(rules.semantic_matches(candidate["types"], spec["rdfClass"])
                                            for candidate in found):
                        diagnostics.append({"code": "VIZ-CONTEXT-NOT-REPRESENTABLE",
                                            "severity": "warning",
                                            "rdfSubject": node["iri"], "rdfPredicate": str(predicate),
                                            "rdfObject": str(target), "message": "No selected contextual target"})
                        continue
                    target_node = deepcopy(found[0])
                    key = [node["occurrence"], name, str(target)]
                    target_node["occurrence"] = "O_" + sha256(repr(key).encode("utf-8")).hexdigest()[:14]
                    target_node["children"] = []
                    target_node.pop("binaryParts", None)
                    target_node["contextPresentation"] = {"spec": spec, "rule": rule}
                    target_node["name"] = display_name(graph, str(target), target_node["name"])
                    children.append(target_node)
                    edges.append({"kind": rule["representation"]["type"], "predicate": name,
                                  "rdfSubject": node["iri"], "rdfObject": str(target),
                                  "source": node["iri"], "target": str(target),
                                  "sourceOccurrence": node["occurrence"],
                                  "targetOccurrence": target_node["occurrence"], "rule": rule})
                    replaced.add(str(target))
            if children:
                items[index] = {
                    "kind": "group", "key": node["occurrence"] + ":reference-context",
                    "label": " ", "direction": "TB",
                    "styleRef": {"fill": "transparent", "stroke": "transparent", "strokeWidth": 0},
                    "children": [node, *children],
                }

    arrange(roots)
    retained = []
    for node in roots:
        iri = node.get("iri")
        if iri not in replaced or node.get("children"):
            retained.append(node)
            continue
        subject = URIRef(iri)
        meaningful = {p for _, p, _ in graph.triples((subject, None, None))}
        meaningful.update(p for _, p, _ in graph.triples((None, None, subject)))
        if meaningful - contexts - {RDF.type, RDFS.label, RDFS.comment}:
            retained.append(node)
    roots[:] = retained
    return edges
