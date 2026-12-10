"""Recover verified message languages without mutating native SHACL reports."""
from collections import Counter
import re

from rdflib import Graph, Literal, URIRef
from rdflib.term import Identifier

from .standard_validator import Rule, SH

_LANGUAGES = {"it", "en"}
_PLACEHOLDER = re.compile(r"\{[?$]([A-Za-z_][A-Za-z0-9_]*)\}")
_FIELDS = {"this": SH.focusNode, "path": SH.resultPath, "value": SH.value}


def result_messages(report: Graph, result: Identifier,
                    rule: Rule) -> tuple[dict[str, str], str]:
    """Return bilingual result messages and their provenance mode.

    Args:
        report: Original native SHACL validation report, read only.
        result: Identifier of the validation result in the report.
        rule: Verified catalog entry identifying the diagnostic shape.
    Returns:
        Messages keyed by language and either ``native`` or
        ``recovered-from-rule``.
    Raises:
        ValueError: Result identity or language provenance is ambiguous,
            missing, or incompatible with the verified rule.
    Notes:
        SH-MSG-03/SH-OUT-02. pySHACL 0.31.0 loses language tags when
        formatting SPARQL messages. Recovery is an exact, unique comparison
        against the verified source templates, not a language guess. Only
        placeholders with a single corresponding native RDF result field
        can be recovered. Other bindings require a separate evidence API.
        Never alter the original RDF report or synthesize missing messages.
    """
    if list(report.objects(result, SH.sourceShape)) != [URIRef(rule.iri)]:
        raise ValueError("Message recovery requires the exact registered shape")
    messages = list(report.objects(result, SH.resultMessage))
    if len(messages) != 2 or any(
        not isinstance(message, Literal) or not str(message).strip()
        for message in messages
    ):
        raise ValueError("Expected exactly two nonempty native result messages")
    if {message.language for message in messages} == _LANGUAGES:
        return {message.language: str(message) for message in messages}, "native"
    if (rule.constraint != str(SH.sparql)
            or list(report.objects(result, SH.sourceConstraintComponent))
            != [SH.SPARQLConstraintComponent]
            or any(message.language is not None or message.datatype is not None
                   for message in messages)):
        raise ValueError("Native result lacks unambiguous bilingual messages")
    templates = dict(rule.messages)
    if len(rule.messages) != 2 or set(templates) != _LANGUAGES:
        raise ValueError("Verified bilingual source templates are unavailable")

    def substitute(match: re.Match[str]) -> str:
        """Resolve only standard bindings exposed by this native result."""
        variable = match.group(1)
        field = _FIELDS.get(variable)
        if field is None:
            raise ValueError(f"Cannot recover language: binding {variable} is not in the native report")
        values = list(report.objects(result, field))
        if len(values) != 1:
            raise ValueError(f"Cannot recover language: binding {variable} is missing or ambiguous")
        return str(values[0])

    rendered = {lang: _PLACEHOLDER.sub(substitute, template)
                for lang, template in templates.items()}
    if (len(set(rendered.values())) != 2
            or Counter(rendered.values()) != Counter(map(str, messages))):
        raise ValueError("Cannot uniquely match native messages to verified language templates")
    return rendered, "recovered-from-rule"
