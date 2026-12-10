"""Acquire verified SHACL knowledge from explicit sources (SH-INT-01/02)."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from typing import TYPE_CHECKING

from rdflib import Graph

from .extractor import Source, extract
from .standard_validator import inspect
from .rule_tester import load_cases, run_cases
from .structural_generator import OntologySource, generate, load_rules

if TYPE_CHECKING:
    from ddta_vocabulary.api import Registry


def acquire(registry: "Registry", sources: tuple[tuple[str, Path], ...],
            generator_rules: Path | None, *, mode: str,
            cases: Path | None = None) -> tuple[Graph, dict]:
    """Compose selected explicit and generated shapes, then verify once.

    Args:
        registry: Captured available vocabulary with an explicit active view.
        sources: Selected active-module Markdown files, owned explicitly.
        generator_rules: Optional configured transformation catalog.
        mode: Explicit candidate trial or dynamically qualified composition.
        cases: Required positive/negative declared case suite in qualified mode.

    Returns:
        Verified shape graph and JSON metadata with rule provenance/coverage.

    Raises:
        ValueError: Empty, invalid or unverified composition.
    Notes:
        Uses the existing extractor, generator and profile verifier. It runs in
        the common acquisition service, not in an analysis worker. A missing
        pySHACL dependency is not a successful verification.
    """
    if mode not in ("candidate", "qualified") or (mode == "qualified") != (cases is not None):
        raise ValueError("Explicit SHACL candidate or qualified mode required")
    active = set(registry.active_modules)
    if any(module not in active for module, _ in sources):
        raise ValueError("SHACL source belongs to an inactive module")
    vocabulary = registry.graph()
    explicit = extract([Source(module, path) for module, path in sources])
    blocks = list(explicit)
    generation = None
    if generator_rules is not None:
        inputs = []
        for module in sorted(active):
            graph = Graph()
            for triple in registry.triples[module]:
                graph.add(triple)
            inputs.append(OntologySource(module, registry.documents[module], graph))
        generated = generate(inputs, load_rules(generator_rules), meta=False)
        if generated.inspection.issues:
            raise ValueError(f"Invalid generated SHACL: {generated.inspection.issues}")
        # The generator already serialized each independently owned rule into
        # a verified block. Reuse those blocks to check cross-source collisions.
        blocks.extend(dict.fromkeys(rule.block for rule in generated.inspection.rules))
        generation = generated.report()
    inspection = inspect(tuple(blocks), vocabulary, meta=True)
    if not inspection.ok:
        raise ValueError(f"SHACL composition not verified: meta={inspection.meta_status}, "
                         f"vocabulary={inspection.vocabulary_status}, "
                         f"rules={len(inspection.rules)}, issues={inspection.issues}")
    if generation is not None:
        # The final composition, not the static generation stage, was verified.
        generation["compositionVerified"] = True
    qualification = None
    if cases is not None:
        declared = load_cases(cases)
        tested = run_cases(inspection, vocabulary, declared)
        if tested["status"] != "passed":
            failures = [item["id"] for item in tested["cases"] if item["status"] != "passed"]
            raise ValueError(f"SHACL qualification failed: cases={failures}; "
                             f"missing={tested['missingCoverage']}")
        qualification = {"document": str(cases), "coverage": tested["coverage"],
                         "caseIds": [item["id"] for item in declared],
                         "caseDigest": sha256(
                             json.dumps(declared, sort_keys=True,
                                ensure_ascii=False).encode("utf-8")).hexdigest()}
    return inspection.graph, {
        "profileVersion": 1,
        "qualificationMode": mode,
        "qualification": qualification,
        "rules": [asdict(rule) for rule in sorted(inspection.rules, key=lambda r: r.iri)],
        "generation": generation,
        "metaStatus": inspection.meta_status,
        "vocabularyStatus": inspection.vocabulary_status,
    }
