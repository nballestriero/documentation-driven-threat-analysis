"""Adapt existing contract comparison and occurrence services (SEC-R2/R4/R5)."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from rdflib import Graph, URIRef

from .occurrences import (complete_contract_derivation, path_between, project_path,
                          unique_element_paths, whole_contract_handoff)
from .specialist import D, S, inverse, reference_paths, target_references


@dataclass(frozen=True)
class Resolution:
    """Result of a registered resolver, including ambiguity candidates."""

    status: str
    rows: tuple[dict, ...] = ()
    candidates: tuple[str, ...] = ()


class Resolvers:
    """Bind existing services to one analysis, without editing RDF sources."""

    def __init__(self, project: Graph, knowledge: Graph, view: Graph,
                 compare: Callable[..., Mapping[str, Any]]) -> None:
        """Bind read-only graph inputs and the existing Contracts service.

        Args:
            project: Asserted project graph.
            knowledge: Captured ontology and specialist reference graph.
            view: Materialized project graph.
            compare: Callable implementing the reference-comparison API.
                Called with project, knowledge and function plus mode and
                reference keywords; returns comparisons and diagnostics.

        Notes:
            Build the occurrence projection once for this resolver instance.
        """
        self.project = project
        self.knowledge = knowledge
        self.view = view
        self.compare = compare
        self.edges = project_path(view)

    def reference_target(self, args: dict, evidence: list[dict]) -> Resolution:
        """Resolve the precise owner reference and occurrence via Contracts."""
        function, effect, target = (URIRef(args[k]) for k in
                                    ('function', 'effect', 'referenceTarget'))
        refs = {ref for kind in self.view.objects(function, D.hasFunctionType)
                if (kind, S.appliesEffect, effect) in self.knowledge
                for ref in target_references(self.knowledge, kind, target)}
        if len(refs) != 1:
            return Resolution('ambiguous' if refs else 'unresolved')
        ref = next(iter(refs))
        result = self.compare(self.project, self.knowledge, function,
                              mode='explicit', reference=ref)
        rows = []
        paths = {tuple(map(str, p)) for p in reference_paths(self.knowledge, ref)}
        selected = {p for p in paths if p[-1] == str(target)}
        if target != ref and len(selected) != 1:
            return Resolution('unresolved')
        for item in result['comparisons']:
            if item['direction'] != 'output' or item['status'] != 'compared':
                continue
            actual = URIRef(item['concrete'])
            pairs = {(tuple(m['referencePath']), tuple(m['concretePath']))
                     for m in item['matches']}
            if target == ref:
                concrete = {tuple(map(str, p)) for p in
                            reference_paths(self.project, actual)}
                pairs = {((), ())} if (paths and concrete and
                    len(pairs) == len(paths) == len(concrete) and
                    {a for a, _ in pairs} == paths and
                    {b for _, b in pairs} == concrete) else set()
            else:
                pairs = {(a, b) for a, b in pairs if a in selected and b}
            for a, b in sorted(pairs):
                rows.append(dict(target=b[-1] if b else str(actual),
                                 referenceContract=str(ref), concreteContract=str(actual),
                                 referencePath=list(a), concretePath=list(b)))
        unique = {repr(row): row for row in rows}
        ambiguous = [finding for finding in result['diagnostics']
                     if finding.get('code') == 'DDTA-RC-AMBIGUOUS'
                     and finding.get('direction') == 'output'
                     and (target == ref or
                          tuple(finding.get('evidence', {}).get('referencePath', ()))
                          in selected)]
        candidates = tuple(sorted({r['target'] for r in rows} |
                                  {c for f in ambiguous for c in
                                   f.get('evidence', {}).get('candidates', ())}))
        if ambiguous:
            return Resolution('ambiguous', candidates=candidates)
        if len(unique) != 1:
            return Resolution('ambiguous' if unique else 'unresolved',
                              candidates=candidates)
        return Resolution('resolved', tuple(unique.values()), candidates)

    def transit_occurrences(self, args: dict, evidence: list[dict]) -> Resolution:
        """Select only documented channel handoffs from the existing projection."""
        resource = URIRef(args['resource'])
        rows = []
        for source, destinations in self.edges.items():
            for node in destinations:
                if node[:2] != (resource, 'transit'):
                    continue
                for receiver in self.edges.get(node, ()):
                    rows.append(dict(target=str(node[2]), sender=str(source[0]),
                                     receiver=str(receiver[0])))
        return Resolution('resolved' if rows else 'unresolved', tuple(rows))

    def inverse_removal(self, args: dict, evidence: list[dict]) -> Resolution:
        """Recognize a unique inverse on an explicitly connected representation.

        Supports unique element paths and explicitly connected whole contracts.
        Composition alone never transfers or removes a protection (SEC-R5).
        """
        operation, effect = (URIRef(args[k]) for k in ('function', 'effect'))
        rows = []
        for source in unique_element_paths(self.view, operation, D.hasInputContract):
            for target in unique_element_paths(self.view, operation, D.hasOutputContract):
                if source == target or (target, D.isDerivedFrom, source) not in self.view:
                    continue
                origins = set()
                for item in evidence:
                    if (item['kind'] != 'representationProtection' or
                            item['effect'] != str(effect) or item['target'] != str(source)):
                        continue
                    origin = URIRef(item['origin']['entity'])
                    binding = unique_element_paths(
                        self.view, origin, D.hasOutputContract).get(source)
                    if binding is None:
                        continue
                    contract, element_path = binding
                    if (str(contract) != item['binding']['concreteContract'] or
                            list(map(str, element_path)) !=
                            item['binding']['concretePath']):
                        continue
                    if not any(inverse(self.knowledge, a, b)
                               for a in self.view.objects(operation, D.hasFunctionType)
                               for b in self.view.objects(origin, D.hasFunctionType)):
                        continue
                    path = path_between(self.edges, (origin, 'output', source),
                                        (operation, 'input', source))
                    if path and all(node[2] == source for node in path):
                        origins.add((origin, item['id']))
                if len(origins) > 1:
                    return Resolution('ambiguous')
                if origins:
                    rows.append(dict(target=str(target), inputTarget=str(source),
                                     origin=str(next(iter(origins))[0]),
                                     originEvidence=next(iter(origins))[1]))
        rows.extend(self._whole_contract_removals(operation, effect, evidence))
        return Resolution('resolved', tuple(rows)) if len(rows) == 1 else Resolution(
            'ambiguous' if rows else 'unresolved')

    def _whole_contract_removals(self, operation: URIRef, effect: URIRef,
                                 evidence: list[dict]) -> list[dict]:
        """Resolve whole-contract removal under the complete linear profile."""
        rows = []
        for item in evidence:
            if (item['kind'] != 'representationProtection' or
                    item['effect'] != str(effect) or
                    item['binding']['concretePath'] or
                    item['target'] != item['binding']['concreteContract']):
                continue
            source = URIRef(item['target'])
            origin = URIRef(item['origin']['entity'])
            if not any(inverse(self.knowledge, a, b)
                       for a in self.view.objects(operation, D.hasFunctionType)
                       for b in self.view.objects(origin, D.hasFunctionType)):
                continue
            if not whole_contract_handoff(self.view, self.edges, origin, operation, source):
                continue
            for target in self.view.objects(operation, D.hasOutputContract):
                if complete_contract_derivation(self.view, operation, source, target):
                    rows.append(dict(target=str(target), inputTarget=str(source),
                                     origin=str(origin), originEvidence=item['id']))
        return rows

    def included_descendants(self, args: dict, evidence: list[dict]) -> Resolution:
        """Project strict descendants of a resolved representation (SEC-07).

        Args:
            args: Function and effect identified by the external rule.
            evidence: Direct evidence produced earlier in the same analysis.

        Returns:
            Coverage rows linked to the original evidence; ambiguous or cyclic
            composition is not resolved by guessing an occurrence.
        """
        rows = []
        for item in evidence:
            if (item['kind'] != 'representationProtection'
                    or item['origin']['entity'] != args['function']
                    or item['effect'] != args['effect']):
                continue
            contract = URIRef(item['binding']['concreteContract'])
            root = tuple(item['binding']['concretePath'])
            try:
                paths = reference_paths(self.view, contract)
            except ValueError:
                return Resolution('unresolved')
            unique = unique_element_paths(
                self.view, URIRef(args['function']), D.hasOutputContract)
            for path in sorted(paths, key=lambda value: tuple(map(str, value))):
                concrete = tuple(map(str, path))
                if len(concrete) <= len(root) or concrete[:len(root)] != root:
                    continue
                if unique.get(path[-1]) != (contract, path):
                    return Resolution('ambiguous')
                rows.append(dict(target=concrete[-1], originEvidence=item['id'],
                                 concretePath=list(concrete)))
        return Resolution('resolved', tuple(rows))

    @staticmethod
    def target_only(args: dict, evidence: list[dict]) -> Resolution:
        """Recognize an explicit non-distributive mode without new evidence."""
        return Resolution('resolved')

    def registry(self) -> dict:
        """Return explicitly registered adapters, never dynamic imports."""
        return {'reference-target': self.reference_target,
                'transit-occurrences': self.transit_occurrences,
                'inverse-removal': self.inverse_removal,
                'included-descendants': self.included_descendants,
                'target-only': self.target_only}
