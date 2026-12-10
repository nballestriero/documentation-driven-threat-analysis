"""Synthetic independent engine for the diagnostic protocol, not a validator."""
from rdflib import URIRef

from ddta_workspace.context import AnalysisContext


def analyze(context: AnalysisContext, options: dict) -> dict:
    """Return a native diagnostic on an observed triple, or a malformed result.

    Args:
        context: Captured project and knowledge contributions.
        options: Test-only switch for an invalid transport envelope.

    Returns:
        Native findings and an independent specialist payload.
    """
    if options.get('malformed'):
        return {'payload': 'missing required findings'}
    subject = URIRef('urn:demo:Result')
    predicate = URIRef('https://w3id.org/ddta/core#maxOccurs')
    value = URIRef('urn:demo:Pressure')
    findings = []
    if (subject, predicate, value) in context.snapshot.graph('model'):
        evidence = {'kind': 'triple', 'graph': 'project',
                    'subject': {'kind': 'iri', 'value': str(subject)},
                    'predicate': str(predicate),
                    'object': {'kind': 'iri', 'value': str(value)},
                    'focus': 'predicate'}
        findings.append({'diagnostic': {'code': 'TEST-NATIVE',
                                       'severity': 'warning',
                                       'message': 'Synthetic finding',
                                       'semanticEvidence': [evidence]}})
    return {'protocolVersion': 1, 'findings': findings, 'payload': {'kind': 'synthetic'}}
