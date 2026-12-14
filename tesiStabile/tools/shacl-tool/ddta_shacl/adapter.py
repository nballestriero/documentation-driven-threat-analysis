"""Apply captured SHACL knowledge through the common execution template."""
from pathlib import Path
from typing import TYPE_CHECKING

from rdflib import Graph, URIRef
from rdflib.term import Identifier

from ddta_diagnostics import classify, load_catalog, load_policy
from ddta_diagnostics.rdf import rdf_term
from ddta_engine.base import DDTAEngine
from ddta_engine.result import EngineOutput, EngineResult

from .extractor import Block
from .projection import evidence_for
from .result_messages import result_messages
from .runtime import execute_native, native_results
from .standard_validator import Rule, SH

if TYPE_CHECKING:
    from ddta_workspace import AnalysisContext

# Stable recognition codes; the actual DDTA severity is external YAML policy.
_CODES = {SH.Violation: "SHACL-VIOLATION", SH.Warning: "SHACL-WARNING",
          SH.Info: "SHACL-INFO"}


def _field(report: Graph, result: Identifier, field: URIRef,
           *, required: bool = True) -> Identifier | None:
    """Read an unambiguous standard report field, preserving RDF identity."""
    values = list(report.objects(result, field))
    if len(values) > 1 or (required and not values):
        raise ValueError(f"Missing or ambiguous native report field: {field}")
    return values[0] if values else None


def _rules(metadata: dict) -> dict[str, Rule]:
    """Restore captured rule metadata without reparsing normative RDF."""
    result = {}
    for row in metadata["rules"]:
        entry = dict(row)
        entry["block"] = Block(**entry["block"])
        for field in ("targets", "messages"):
            entry[field] = tuple(tuple(item) for item in entry[field])
        for field in ("paths", "severity", "queries"):
            entry[field] = tuple(entry[field])
        rule = Rule(**entry)
        if rule.iri in result:
            raise ValueError("Duplicate captured SHACL rule")
        result[rule.iri] = rule
    if not result:
        raise ValueError("No captured SHACL rules")
    return result


def project_findings(project: Graph, shapes: Graph, report: Graph,
                     metadata: dict, policy: dict, language: str
                     ) -> tuple[list[dict], list[dict]]:
    """Project native results, retaining unprojectable ones as explicit errors.

    Args:
        project: Original model graph for semantic evidence.
        shapes: Verified captured shape graph.
        report: Original native report, never modified.
        metadata: Captured verified catalog, including rule provenance.
        policy: Validated common Diagnostic Tool policy.
        language: Requested message language (it or en).

    Returns:
        Common findings and projection errors. An error is about diagnostic
        projection, not evidence that the project itself violates a rule.
        The caller retains the full report even if a projection is incomplete.
    """
    rules = _rules(metadata)
    findings = []
    errors = []
    for result in sorted(native_results(report), key=lambda term: term.n3()):
        try:
            focus = _field(report, result, SH.focusNode)
            path = _field(report, result, SH.resultPath, required=False)
            value = _field(report, result, SH.value, required=False)
            shape = _field(report, result, SH.sourceShape)
            component = _field(report, result, SH.sourceConstraintComponent)
            severity = _field(report, result, SH.resultSeverity)
            if not isinstance(shape, URIRef) or str(shape) not in rules:
                raise ValueError("Unregistered native sourceShape")
            rule = rules[str(shape)]
            if severity not in _CODES or rule.severity != (str(severity),):
                raise ValueError("Native severity differs from verified rule")
            messages, mode = result_messages(report, result, rule)
            evidence = evidence_for(project, shapes, shape, focus, path, value, component)
            diagnostic = classify({"code": _CODES[severity],
                "ruleId": rule.iri, "message": messages[language],
                "messages": messages, "messageMode": mode,
                "nativeSeverity": str(severity), "nativeResult": rdf_term(result),
                "focusNode": rdf_term(focus),
                "resultPath": rdf_term(path) if path is not None else None,
                "value": rdf_term(value) if value is not None else None,
                "sourceConstraintComponent": str(component),
                "semanticEvidence": evidence}, policy)
            findings.append({"diagnostic": diagnostic})
        except (KeyError, ValueError) as exc:
            error = {"nativeResult": rdf_term(result), "error": str(exc)}
            errors.append(error)
            findings.append({"diagnostic": classify({
                "code": "SHACL-PROJECTION-ERROR",
                "message": "Native SHACL result cannot be projected: " + str(exc),
                "nativeResult": error["nativeResult"], "semanticEvidence": []}, policy)})
    return findings, errors


class ShaclAdapter(DDTAEngine["AnalysisContext"]):
    """Adapter: captured knowledge in, native report and evidence out."""

    def analyze(self, context: "AnalysisContext", options: dict) -> EngineOutput:
        """Execute the existing SHACL profile without normative file reads.

        Only policy and presentation language are engine options; the common
        acquisition service controls shape selection and verification.
        """
        if context.knowledge is None or context.knowledge_error is not None:
            raise ValueError("SHACL requires complete normative knowledge")
        if not context.full_model:
            raise ValueError("SHACL requires the complete model")
        artifact = context.knowledge.artifact("shacl")
        if artifact is None or artifact.error is not None:
            raise ValueError("No verified SHACL knowledge")
        if set(options) - {"policy", "language"}:
            raise ValueError("Unknown SHACL options")
        language = options.get("language", "it")
        if language not in ("it", "en"):
            raise ValueError("Expected it or en language")
        root = Path(__file__).parent
        catalog = load_catalog(root / "diagnostic-catalog.yaml")
        source = options.get("policy", root / "diagnostic-policy.yaml")
        if "policy" in options and not isinstance(source, dict):
            raise ValueError("SHACL policy must be a JSON object")
        policy = load_policy(source, catalog=catalog)
        project = context.snapshot.graph("model")
        shapes = artifact.graph()
        metadata = artifact.metadata()
        # KC-02 / SH-INT-04: reference facts are available during validation;
        # the runtime selects primary focus nodes separately from evaluation.
        conforms, report = execute_native(
            project, context.knowledge.ontology_graph(), shapes,
            references=context.knowledge.reference_graph(),
        )
        findings, errors = project_findings(project, shapes, report, metadata,
                                            policy, language)
        # Preserve the report even when a native finding cannot be projected.
        # Turtle is a graph representation; the typed triples retain identities.
        native_triples = [[rdf_term(term) for term in triple]
                          for triple in sorted(report, key=lambda t: tuple(v.n3() for v in t))]
        return {"findings": findings, "payload": {
            "nativeConforms": conforms, "nativeReport": report.serialize(format="turtle"),
            "nativeTriples": native_triples, "projectionComplete": not errors,
            "projectionErrors": errors, "policy": policy["id"],
            "knowledgeRevision": context.knowledge.revision,
            "qualificationMode": metadata["qualificationMode"],
            "ruleCatalog": metadata, "findingCount": len(findings)}}


def analyze(context: "AnalysisContext", options: dict) -> EngineResult:
    """Registered independent worker entry point (INT-API-04)."""
    return ShaclAdapter().run(context, options)
