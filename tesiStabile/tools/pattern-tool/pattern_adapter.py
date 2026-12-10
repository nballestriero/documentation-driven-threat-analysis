"""Apply captured pattern knowledge through the common DDTA execution template."""
from typing import TYPE_CHECKING

from rdflib import Graph, URIRef

from ddta_diagnostics.evidence import validate_evidence
from ddta_diagnostics.rdf import rdf_term
from ddta_engine.base import DDTAEngine
from ddta_engine.result import EngineOutput, EngineResult
from pattern_engine import run_pattern, triples
from pattern_knowledge import restore

if TYPE_CHECKING:
    from ddta_workspace import AnalysisContext


def match_evidence(pattern: dict, match: dict, project: Graph) -> list[dict]:
    """Return common anchors for asserted match triples only (PAT-INT-04).

    Inferred triples remain in native evidence with their original origin;
    they are not represented as observed triples or fictitious locations.
    """
    values = {URIRef(role): URIRef(term['value'])
              for role, term in match['bindings'].items()}
    result = []
    for triple in triples(pattern['graph']):
        subject, predicate, obj = (values.get(term, term) for term in triple)
        if (subject, predicate, obj) in project:
            result.append(validate_evidence({"kind": "triple", "graph": "project",
                "subject": rdf_term(subject), "predicate": str(predicate),
                "object": rdf_term(obj), "focus": "object"}))
    return result


class PatternAdapter(DDTAEngine["AnalysisContext"]):
    """Recognize occurrences without classifying recognition as an error."""

    def analyze(self, context: "AnalysisContext", options: dict) -> EngineOutput:
        """Use captured definitions and preserve independent native results.

        Args:
            context: Full model and immutable knowledge snapshot.
            options: Optional explicit pattern IDs and inference override.

        Returns:
            Empty diagnostic findings and specialist recognition payload.
        """
        if context.knowledge is None or context.knowledge_error is not None:
            raise ValueError("Patterns requires complete normative knowledge")
        if not context.full_model:
            raise ValueError("Patterns requires the complete model")
        artifact = context.knowledge.artifact('patterns')
        if artifact is None or artifact.error is not None:
            raise ValueError("No captured pattern knowledge")
        if set(options) - {'patternIds', 'inference'}:
            raise ValueError("Unknown Patterns options")
        metadata = artifact.metadata()
        entries = {entry['id']: entry for entry in metadata['patterns']}
        selected = options.get('patternIds', sorted(entries))
        if (not isinstance(selected, list) or any(not isinstance(key, str)
                or key not in entries for key in selected)
                or len(set(selected)) != len(selected)):
            raise ValueError("Unknown or duplicate selected pattern ID")
        profile = options.get('inference')
        if 'inference' in options and profile not in ('none', 'rdfs-chain'):
            raise ValueError("Unknown pattern inference profile")
        project = context.snapshot.graph('model')
        ontology = context.knowledge.ontology_graph()
        graph = artifact.graph()
        results = []
        for key in sorted(selected):
            pattern = restore(graph, entries[key])
            native = run_pattern(pattern, project, ontology,
                                 context.knowledge.active_modules, profile)
            anchors = [{"matchId": match['id'], "semanticEvidence":
                        match_evidence(pattern, match, project)}
                       for match in native['matches']]
            results.append({"id": key, "native": native, "matchEvidence": anchors})
        return {"findings": [], "payload": {
            "knowledgeRevision": context.knowledge.revision,
            "projectRevision": context.snapshot.revision,
            "experimental": metadata['experimental'],
            "excludedProposed": metadata['excludedProposed'],
            "patternCount": len(results), "patterns": results}}


def analyze(context: "AnalysisContext", options: dict) -> EngineResult:
    """Registered worker entry point (INT-API-04, PAT-INT-03)."""
    return PatternAdapter().run(context, options)
