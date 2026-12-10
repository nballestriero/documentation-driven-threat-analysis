"""Vocabulary adapter using the DDTA execution template (VOC-VAL-05)."""
from pathlib import Path
from typing import TYPE_CHECKING

from ddta_diagnostics import classify, load_catalog, load_policy
from ddta_engine.base import DDTAEngine
from ddta_engine.result import EngineOutput, EngineResult

from .validation import recognize

if TYPE_CHECKING:
    from ddta_workspace import AnalysisContext


class VocabularyAdapter(DDTAEngine["AnalysisContext"]):
    """Connect the standalone recognizer to captured project and knowledge."""

    def analyze(self, context: "AnalysisContext", options: dict) -> EngineOutput:
        """Recognize and classify without loading ontology or model sources.

        Args:
            context: Captured model and active/available vocabulary.
            options: Controlled namespace list and optional policy object.

        Returns:
            Common findings and specialist coverage metadata.
        """
        if context.knowledge is None or context.knowledge_error is not None:
            raise ValueError("Vocabulary requires complete normative knowledge")
        if set(options) - {"controlledNamespaces", "policy"}:
            raise ValueError("Unknown Vocabulary options")
        scopes = options.get("controlledNamespaces")
        if not isinstance(scopes, list):
            raise ValueError("Vocabulary requires controlledNamespaces")
        root = Path(__file__).parent
        catalog = load_catalog(root / "diagnostic-catalog.yaml")
        source = options.get("policy", root / "diagnostic-policy.yaml")
        if "policy" in options and not isinstance(source, dict):
            raise ValueError("Vocabulary policy must be a JSON object")
        policy = load_policy(source, catalog=catalog)
        findings = [classify(item, policy) for item in recognize(
            context.snapshot.graph("model"), context.knowledge.vocabulary, scopes)]
        return {"findings": [{"diagnostic": item} for item in findings],
                "payload": {"controlledNamespaces": scopes,
                            "findingCount": len(findings), "policy": policy["id"]}}


def analyze(context: "AnalysisContext", options: dict) -> EngineResult:
    """Expose the versioned worker entry point through the common template."""
    return VocabularyAdapter().run(context, options)
