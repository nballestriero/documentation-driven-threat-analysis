"""Registered SECURITY worker adapter (INT-API-04, VS-MOD-01/03).

Connect captured knowledge, model or selected-process evaluation and common diagnostics.
No runtime imports of the editor, source parsing or new security reasoning.
"""
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from rdflib import URIRef

from ddta_engine.base import DDTAEngine
from ddta_engine.result import EngineOutput, EngineResult
from pattern_knowledge import restore

from .diagnostics import SecurityDiagnosticAdapter
from .interpreter import analyze_goals
from .path_analysis import analyze_paths
from .semantics import restore_semantics

if TYPE_CHECKING:
    from ddta_workspace import AnalysisContext


# Select a shipped classification document, not a severity in Python.
_DIAGNOSTIC_FILES = {
    'design': 'diagnostic-default.yaml',
    'review': 'diagnostic-review.yaml',
}


def _process_iri(value: object) -> URIRef:
    """Check the explicit process selector before invoking the path service.

    Args:
        value: JSON option supplied by the analysis profile.

    Returns:
        Absolute process IRI; membership is checked by the path service.

    Raises:
        ValueError: The selector is empty, non-textual or not absolute.

    Notes:
        No CURIE expansion or network resolution. This is a conservative
        option check, not a complete RFC 3987 validator (SEC-W-07).
    """
    if (not isinstance(value, str) or not value
            or any(c.isspace() or ord(c) < 32 or c in '<>"{}|\\^`'
                   for c in value)):
        raise ValueError('Invalid SECURITY processIri')
    if not urlsplit(value).scheme:
        raise ValueError('SECURITY processIri must be an absolute IRI')
    return URIRef(value)


class SecurityAdapter(DDTAEngine["AnalysisContext"]):
    """Use the common execution template for one captured model revision."""

    def analyze(self, context: "AnalysisContext", options: dict) -> EngineOutput:
        """Evaluate the complete model and adapt its documentary findings.

        Args:
            context: Captured model and active normative knowledge.
            options: Optional evaluationPolicy ID and diagnosticPolicy name
                (design or review). Default: captured evaluation policy and
                shipped design classification. All acquired SEC-POL
                declarations are evaluated; no undeclared requirements.
                Optional processIri selects one process for path analysis.

        Returns:
            Standard findings and native global or selected-process result.

        Raises:
            ValueError: Incomplete context, missing semantics, invalid options
                or inconsistent captured dependencies.

        Notes:
            SEC-POL uses existing Pattern Engine definitions, not another
            worker's report. Process selection is explicit; no automatic scan.
            The diagnostic adapter owns classification; source positions
            remain the coordinator's responsibility (DG-EVD, VS-MOD).
        """
        if set(options) - {
            'evaluationPolicy', 'diagnosticPolicy', 'processIri',
        }:
            raise ValueError('Unknown SECURITY worker options')
        process = None
        if 'processIri' in options:
            process = _process_iri(options['processIri'])
        policy_id = options.get('evaluationPolicy')
        if ('evaluationPolicy' in options
                and (not isinstance(policy_id, str) or not policy_id)):
            raise ValueError('Invalid SECURITY evaluationPolicy')
        classification = options.get('diagnosticPolicy', 'design')
        if (not isinstance(classification, str)
                or classification not in _DIAGNOSTIC_FILES):
            raise ValueError('Unknown SECURITY diagnosticPolicy')
        knowledge = context.knowledge
        if (knowledge is None or context.knowledge_error is not None
                or not context.full_model or not context.snapshot.complete):
            raise ValueError('SECURITY requires complete model and knowledge')
        artifact = knowledge.artifact('security')
        if artifact is None or artifact.error is not None:
            raise ValueError('No valid captured SECURITY knowledge')
        metadata = artifact.metadata()
        captured = metadata.get('evaluationSemantics')
        if not isinstance(captured, dict):
            raise ValueError('SECURITY evaluation semantics not configured')
        # The acquisition layer adds provenance for watching saved files.
        # Only the actual captured catalog belongs to its canonical digest.
        snapshot = restore_semantics({
            key: value for key, value in captured.items()
            if key != 'manifestPath'
        })
        rules = metadata['policies']
        patterns = {}
        if rules:
            component = knowledge.artifact('patterns')
            if component is None or component.error is not None:
                raise ValueError('SEC-POL requires captured pattern knowledge')
            graph = component.graph()
            entries = {entry['id']: entry
                       for entry in component.metadata()['patterns']}
            for key in sorted({rule['pattern'] for rule in rules}):
                if key not in entries:
                    raise ValueError(f'No captured pattern: {key}')
                patterns[key] = restore(graph, entries[key])
        project = context.snapshot.graph('model')
        comparison = knowledge.comparison_graph()
        if process is None:
            result = analyze_goals(
                project, comparison, snapshot, policy_id=policy_id,
                patterns=patterns, requirement_policies=rules,
                modules=knowledge.active_modules,
            )
        else:
            # SEC-W-07: retain the native path envelope, including global
            # evaluation. The path service owns topology and scope selection.
            result = analyze_paths(
                project, comparison, snapshot, process,
                policy_id=policy_id, evaluate_goals=True,
                patterns=patterns, requirement_policies=rules,
                modules=knowledge.active_modules,
            )
            if 'process-not-typed' in result['topologyIssues']:
                raise ValueError('Selected IRI is not a process in the model')
        source = Path(__file__).parent / _DIAGNOSTIC_FILES[classification]
        # Reuse the specialist hook; the outer DDTAEngine.run attaches and
        # validates the only common envelope (no nested worker invocation).
        return SecurityDiagnosticAdapter(source).analyze(
            (project, result), {'include_analysis_issues': True})


def analyze(context: "AnalysisContext", options: dict) -> EngineResult:
    """Expose the registered local entry point through the common template."""
    return SecurityAdapter().run(context, options)
