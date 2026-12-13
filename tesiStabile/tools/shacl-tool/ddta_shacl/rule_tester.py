"""Run declarative cases against actual SHACL reports (SH-TEST-01/05)."""
from collections import Counter
from typing import Any
import json
from pathlib import Path

from rdflib import Graph, Literal, RDF, URIRef
from rdflib.term import Identifier

from .result_messages import result_messages
from .runtime import execute_native, native_results

from .standard_validator import Inspection, SH


def load_cases(path: Path) -> list[dict[str, Any]]:
    """Read a JSON suite; reject duplicate keys and invalid case identities.

    Args:
        path: Explicit JSON file containing the cases array.
    Returns:
        Cases ready for independent execution.
    Raises:
        ValueError: Invalid suite or duplicate identifiers.
    """
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        """Reject ambiguous JSON case fields before schema checks.

        Args:
            pairs: Decoded object members in source order.
        Returns:
            Case object with unique keys.
        Raises:
            ValueError: A duplicate key is encountered.
        """
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    if not isinstance(data, dict) or set(data) != {"cases"} or not isinstance(data["cases"], list):
        raise ValueError("Expected a cases array")
    seen = set()
    for case in data["cases"]:
        if not isinstance(case, dict) or set(case) != {"id", "rule", "data", "expected"}:
            raise ValueError("Case requires id, rule, data, expected")
        if any(not isinstance(case[key], str) or not case[key].strip() for key in ("id", "rule", "data")):
            raise ValueError("Case id, rule and data must be nonempty strings")
        if case["id"] in seen:
            raise ValueError(f"Duplicate case: {case['id']}")
        seen.add(case["id"])
        if not isinstance(case["expected"], list):
            raise ValueError("Expected must be an array of complete result projections")
        for row in case["expected"]:
            fields = {"focusNode", "resultPath", "value", "sourceShape", "sourceConstraintComponent", "resultSeverity", "messages"}
            if not isinstance(row, dict) or set(row) != fields:
                raise ValueError("Expected result requires all seven projection fields")
            if row["sourceShape"] != URIRef(case["rule"]).n3():
                raise ValueError("Expected sourceShape must identify the tested rule")
            if any(row[k] is not None and not isinstance(row[k], str) for k in fields - {"messages"}):
                raise ValueError("RDF term expectations must be N3 strings or null")
            if not isinstance(row["messages"], dict) or set(row["messages"]) != {"it", "en"} or any(not isinstance(v, str) or not v.strip() for v in row["messages"].values()):
                raise ValueError("Expected exact Italian and English messages")
    return data["cases"]


def project_results(
    report: Graph, rule: str, *,
    verified_messages: dict[Identifier, dict[str, str]] | None = None,
) -> list[dict[str, Any]]:
    """Project standard result terms and bilingual messages, preserving absence.

    Args:
        report: Original RDF validation report.
        rule: IRI of the selected diagnostic shape.
        verified_messages: Optional language mapping verified by result_messages.
            Without it, preserve the native result language tags.
    Returns:
        Result projections; extra/missing messages cause a mismatch.
    Raises:
        ValueError: An expected single-valued result property is ambiguous.
    Notes:
        N3 retains IRI versus literal, language and datatype. Blank node
        identifiers and complex paths are not portable test expectations in R1.
    """
    rows = []
    for result in native_results(report):
        if (result, SH.sourceShape, URIRef(rule)) not in report:
            continue
        row = {}
        for field in ("focusNode", "resultPath", "value", "sourceShape", "sourceConstraintComponent", "resultSeverity"):
            terms = list(report.objects(result, SH[field]))
            if len(terms) > 1:
                raise ValueError(f"Ambiguous result field: {field}")
            row[field] = terms[0].n3() if terms else None
        messages: dict[str, Any] = {}
        for message in report.objects(result, SH.resultMessage):
            lang = message.language if isinstance(message, Literal) else None
            key = lang or "und"
            if key in messages:
                if not isinstance(messages[key], list):
                    messages[key] = [messages[key]]
                messages[key].append(str(message))
                messages[key].sort()
            else:
                messages[key] = str(message)
        row["messages"] = (verified_messages[result]
                           if verified_messages is not None else messages)
        rows.append(row)
    return sorted(rows, key=lambda row: json.dumps(row, sort_keys=True))


def run_cases(inspection: Inspection, vocabulary: Graph,
              cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify cases independently using the actual pySHACL engine.

    Args:
        inspection: Successfully verified candidate rules.
        vocabulary: Asserted ontology graph used in static verification.
        cases: Validated declarative suite.
    Returns:
        Per-case status, expected/actual projections, raw reports and coverage.
    Raises:
        ValueError: Candidate is not verified or a case refers to an unknown rule.
    Notes:
        All rules are run together to preserve composed semantics, but the
        assertions concern the named rule only. A case must actually exercise
        its target: a zero-result case alone does not demonstrate applicability.
        Applicability is reviewed in fixtures, not inferred from zero results.
    """
    if not inspection.ok:
        raise ValueError("Static, vocabulary and Meta-SHACL verification must pass first")
    known = {rule.iri: rule for rule in inspection.rules}
    coverage = {rule: {"positive": 0, "negative": 0} for rule in sorted(known)}
    results = []
    for case in cases:
        rule = case["rule"]
        if rule not in known:
            raise ValueError(f"Unknown rule: {rule}")
        outcome = {"id": case["id"], "rule": rule, "expected": case["expected"]}
        try:
            data = Graph().parse(data=case["data"], format="turtle")
            conforms, report = execute_native(data, vocabulary, inspection.graph)
            outcome.update(nativeConforms=bool(conforms),
                           nativeReport=report.serialize(format="turtle"))
            verified_messages = {}
            message_modes = Counter()
            for result in native_results(report):
                shapes = list(report.objects(result, SH.sourceShape))
                if len(shapes) != 1 or not isinstance(shapes[0], URIRef) or str(shapes[0]) not in known:
                    raise ValueError("Primary result has no unique registered sourceShape")
                for field in (SH.focusNode, SH.sourceConstraintComponent, SH.resultSeverity):
                    if len(list(report.objects(result, field))) != 1:
                        raise ValueError(f"Missing or ambiguous result field: {field}")
                messages, mode = result_messages(report, result, known[str(shapes[0])])
                verified_messages[result] = messages
                message_modes[mode] += 1
            outcome["messageModes"] = dict(sorted(message_modes.items()))
            actual = project_results(report, rule, verified_messages=verified_messages)
            expected = case["expected"]
            key = lambda row: json.dumps(row, ensure_ascii=False, sort_keys=True)
            passed = Counter(map(key, expected)) == Counter(map(key, actual))
            outcome.update(status="passed" if passed else "failed", actual=actual)
            if passed:
                coverage[rule]["negative" if expected else "positive"] += 1
        except Exception as exc:
            outcome.update(status="failed", error=str(exc))
        results.append(outcome)
    missing = [rule for rule, counts in coverage.items() if not all(counts.values())]
    return {"status": "passed" if results and not missing and all(r["status"] == "passed" for r in results) else "failed",
            "cases": results, "coverage": coverage, "missingCoverage": missing}
