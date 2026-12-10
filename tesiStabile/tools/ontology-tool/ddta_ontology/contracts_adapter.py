"""Adapt the existing public comparator without duplicating its semantics."""
from rdflib import URIRef
from rdflib.namespace import RDF, RDFS

from typing import TYPE_CHECKING

from ddta_engine.base import DDTAEngine
from ddta_engine.result import EngineOutput, EngineResult

if TYPE_CHECKING:
    from ddta_workspace import AnalysisContext


FUNCTION = URIRef("https://w3id.org/ddta/core#Function")


def _compare_functions(context: "AnalysisContext", options: dict) -> dict:
    """Compare explicitly typed functions, including declared subclasses.

    Args:
        context: Selected project and active normative knowledge.
        options: Comparator options (mode and limit).

    Returns:
        Original structured results, one per selected function.

    Notes:
        No inference beyond the explicit subclass hierarchy is performed in
        function discovery. The comparator retains all semantic decisions.

    References:
        VS-ARCH-03, VS-RC-01, VS-RC-03.
    """
    from ddta_ontology.reference_comparison import compare

    project = context.snapshot.graph("model")
    if context.knowledge is None or context.knowledge_error is not None:
        raise ValueError("Contracts requires complete normative knowledge")
    knowledge = context.knowledge.comparison_graph()
    classes = {FUNCTION}
    pending = [FUNCTION]
    while pending:
        parent = pending.pop()
        for graph in (project, knowledge):
            for child in graph.subjects(RDFS.subClassOf, parent):
                if isinstance(child, URIRef) and child not in classes:
                    classes.add(child)
                    pending.append(child)
    functions = {s for cls in classes for s in project.subjects(RDF.type, cls)
                 if isinstance(s, URIRef)}
    results = [compare(project, knowledge, function, **options)
               for function in sorted(functions)]
    return {"functions": results}


class ContractsAdapter(DDTAEngine["AnalysisContext"]):
    """Adapt the frozen comparator to the common transport contract."""

    def analyze(self, context: "AnalysisContext", options: dict) -> EngineOutput:
        """Preserve specialist results and project findings with function context."""
        payload = _compare_functions(context, options)
        findings = [{"diagnostic": finding, "contextResource": item["function"]}
                    for item in payload["functions"]
                    for finding in item["diagnostics"]]
        return {"findings": findings, "payload": payload}


def analyze(context: "AnalysisContext", options: dict) -> EngineResult:
    """Public worker entry point; all Python adapters may reuse the template."""
    return ContractsAdapter().run(context, options)
