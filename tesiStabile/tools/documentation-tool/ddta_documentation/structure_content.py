"""Content checks over the indexed Markdown snapshot (DV-S06–09)."""
from __future__ import annotations

import re

from ddta_markdown import ListItem

from .document_models import DocumentRecord
from .schema_models import (
    DocumentSchemaSnapshot, DocumentTypeSchema, OntologySchema, SchemaOrigin,
)
from .structure_models import (
    StructureCheckResult, StructureEvidence, StructureFinding,
    _document_evidence, _evidence, _finding,
)

_TITLE = "DV-S06"
_SECTIONS = "DV-S07"
_TURTLE = "DV-S08"
_VERIFICATION = "DV-S09"
_CONTENT_RULES = (_TITLE, _SECTIONS, _TURTLE, _VERIFICATION)


def _open_root_fence(record: DocumentRecord) -> bool:
    """Identify an unfinished root fence that may conceal later content."""
    return any(
        block.top_level and not block.closed
        for block in record.document.fenced_blocks
    )


def _title_check(
    schema: DocumentSchemaSnapshot, record: DocumentRecord, *, open_root: bool,
) -> StructureCheckResult:
    """Check root H1 cardinality, position and exact written title."""
    metadata = record.metadata
    assert metadata is not None
    origins = (schema.common.origin,)
    headings = tuple(h for h in record.document.find_headings(level=1)
                     if not h.context)
    issues: list[StructureFinding] = []
    reason = None
    if not headings:
        if open_root:
            reason = "An unfinished root fence may conceal the title."
        else:
            issues.append(_finding(
                _TITLE, "TITLE-MISSING", "A top-level H1 title is required.",
                (_document_evidence(record),), origins, field="title",
            ))
    elif len(headings) > 1:
        issues.append(_finding(
            _TITLE, "TITLE-DUPLICATE", "Exactly one top-level H1 is allowed.",
            tuple(_evidence(record, h.span) for h in headings),
            origins, field="title",
        ))
        reason = "No unique H1 can be compared with the metadata title."
    else:
        heading = headings[0]
        block = record.metadata_blocks[0].fence
        anchor = (_evidence(record, heading.span),)
        preceding = record.document.source[block.span.end:heading.span.start]
        if heading.span.start >= block.span.end and preceding.strip():
            issues.append(_finding(
                _TITLE, "TITLE-POSITION",
                "The H1 must immediately follow the metadata fence.",
                anchor, origins, field="title",
            ))
        # A heading before metadata already violates DV-S02.
        title = metadata.get("title")
        if not isinstance(title, str) or not title.strip():
            reason = "No usable metadata title for comparison."
        elif heading.title != title:
            issues.append(_finding(
                _TITLE, "TITLE-MISMATCH",
                "The written H1 differs from the metadata title.",
                anchor + (_evidence(record, block.span),),
                origins, field="title",
            ))
        if open_root:
            reason = ("An unfinished root fence may conceal further H1 "
                      "headings.") if reason is None else (
                          reason + " An unfinished root fence may conceal "
                          "further H1 headings."
                      )
    return StructureCheckResult(_TITLE, tuple(issues), reason)


def _sections_check(
    contract: DocumentTypeSchema, record: DocumentRecord, *, open_root: bool,
) -> StructureCheckResult:
    """Interpret required, optional and additional root H2 sections."""
    sections = contract.sections
    origins = (contract.origin,)
    grouped: dict[str, list[StructureEvidence]] = {}
    for heading in record.document.find_headings(level=2):
        if not heading.context:
            grouped.setdefault(heading.title, []).append(
                _evidence(record, heading.span),
            )
    issues: list[StructureFinding] = []
    for name in sections.required:
        if name not in grouped and not open_root:
            issues.append(_finding(
                _SECTIONS, "SECTION-MISSING",
                f"Required section {name!r} is missing.",
                (_document_evidence(record),), origins, field=name,
            ))
    declared = set(sections.required + sections.optional)
    for name, evidence in grouped.items():
        if name not in declared and not sections.additional_sections:
            issues.append(_finding(
                _SECTIONS, "SECTION-UNKNOWN",
                f"Section {name!r} is not admitted.",
                tuple(evidence), origins, field=name,
            ))
        if len(evidence) > 1:
            issues.append(_finding(
                _SECTIONS, "SECTION-DUPLICATE",
                f"Section {name!r} is repeated.",
                tuple(evidence), origins, field=name,
            ))
    reason = ("An unfinished root fence may conceal further sections."
              if open_root else None)
    return StructureCheckResult(_SECTIONS, tuple(issues), reason)


def _turtle_check(
    ontology: OntologySchema, origin: SchemaOrigin, record: DocumentRecord,
    *, open_root: bool,
) -> StructureCheckResult:
    """Check semantic fence presence and shape, never parse RDF."""
    blocks = record.turtle_blocks
    origins = (origin,)
    if not ontology.allowed:
        issues = ()
        if blocks:
            issues = (_finding(
                _TURTLE, "TURTLE-FORBIDDEN",
                "Turtle fences are not allowed by the document contract.",
                tuple(_evidence(record, block.span) for block in blocks),
                origins,
            ),)
        reason = ("An unfinished root fence may conceal further content."
                  if open_root and not blocks else None)
        return StructureCheckResult(_TURTLE, issues, reason)

    issues_list: list[StructureFinding] = []
    usable = 0
    for block in blocks:
        anchor = (_evidence(record, block.span),)
        opening = record.document.extract(block.opening_span)
        valid = True
        if block.info != "turtle":
            issues_list.append(_finding(
                _TURTLE, "TURTLE-INFO",
                "A semantic Turtle fence must have exact info string "
                "'turtle'.",
                anchor, origins,
            ))
            valid = False
        if not block.top_level or not opening.startswith(block.delimiter):
            issues_list.append(_finding(
                _TURTLE, "TURTLE-POSITION",
                "Turtle fences must be top-level and start at column zero.",
                anchor, origins,
            ))
            valid = False
        if not block.closed:
            issues_list.append(_finding(
                _TURTLE, "TURTLE-UNCLOSED", "Turtle fence is not closed.",
                anchor, origins,
            ))
            valid = False
        usable += int(valid)
    reason = ("An unfinished root fence may conceal further content."
              if open_root else None)
    if ontology.required and not usable:
        if not blocks and not open_root:
            issues_list.append(_finding(
                _TURTLE, "TURTLE-MISSING", "A Turtle fence is required.",
                (_document_evidence(record),), origins,
            ))
        elif blocks:
            # Do not advertise missing Turtle when an invalid one is observed.
            reason = "No observed Turtle fence is structurally usable."
    return StructureCheckResult(_TURTLE, tuple(issues_list), reason)


# Only the logical label prefix is interpreted here, after the common
# Markdown service has determined the list item's existence and marker.
# Canonical separator is an em dash; practical typographic variants
# are admitted only with an unambiguous boundary.
_SEPARATOR = re.compile(r"(?:[ \t]+[—–-](?:[ \t]+|$)|:(?:[ \t]+|$))")


def _condition_prefix(
    record: DocumentRecord, item: ListItem,
) -> tuple[str | None, str]:
    """Extract the written label and first-line text from one real item.

    No Markdown reparse or arbitrary scanning of text for identifiers.
    Identifiers may be plain or surrounded by a single strong delimiter.
    """
    source = record.document.extract(item.span)
    first_line = re.split(r"\r\n|\r|\n", source, maxsplit=1)[0]
    line = first_line.lstrip(" \t")
    if not line.startswith(item.marker):
        return None, ""
    payload = line[len(item.marker):].strip()
    for delimiter in ("**", "__"):
        if payload.startswith(delimiter):
            end = payload.find(delimiter, len(delimiter))
            if end < 0:
                return None, ""
            rest = payload[end + len(delimiter):]
            separator = _SEPARATOR.match(rest)
            if separator is None:
                return None, ""
            return payload[len(delimiter):end], rest[separator.end():].strip()
    separator = _SEPARATOR.search(payload)
    if separator is None or separator.start() == 0:
        return None, ""
    return (payload[:separator.start()].strip(),
            payload[separator.end():].strip())


def _verification_check(
    contract: DocumentTypeSchema, record: DocumentRecord, *, open_root: bool,
) -> StructureCheckResult | None:
    """Check direct list conditions in the declared unique root H2 section."""
    spec = contract.verification
    if spec is None:
        return None
    sections = record.document.find_sections(
        title=spec.section, level=2, context=(),
    )
    if not sections and spec.section in contract.sections.optional:
        if not open_root:
            return None
    if len(sections) != 1:
        return StructureCheckResult(
            _VERIFICATION,
            incomplete_reason="No unique declared Verification section.",
        )
    section = sections[0]
    origins = (contract.origin,)
    anchor = (_evidence(record, section.heading.span),)
    issues: list[StructureFinding] = []
    identifiers: dict[str, list[StructureEvidence]] = {}
    valid_count = 0
    for item in record.document.find_list_items(section=section):
        # A direct root list has only its containing list in the context.
        # Nested/quoted lists are explanatory material, not conditions.
        if item.depth != 1 or len(item.context) != 1:
            continue
        evidence = _evidence(record, item.span)
        label, text = _condition_prefix(record, item)
        if label is None or spec.identifier_pattern.fullmatch(label) is None:
            issues.append(_finding(
                _VERIFICATION, "VERIFICATION-FORMAT",
                "Expected a declared condition identifier and separator.",
                (evidence,), origins, field=spec.section,
            ))
            continue
        identifiers.setdefault(label, []).append(evidence)
        if not text:
            issues.append(_finding(
                _VERIFICATION, "VERIFICATION-TEXT",
                f"Condition {label!r} needs nonempty initial text.",
                (evidence,), origins, field=spec.section,
            ))
        else:
            valid_count += 1
    if spec.unique_identifiers:
        for label, occurrences in identifiers.items():
            if len(occurrences) > 1:
                issues.append(_finding(
                    _VERIFICATION, "VERIFICATION-DUPLICATE",
                    f"Condition identifier {label!r} is repeated.",
                    tuple(occurrences), origins, field=spec.section,
                ))
    # A root fence elsewhere in the source cannot hide items within a
    # section already closed by a later root heading. Only an overlapping
    # unfinished root fence may conceal more conditions in this section.
    hidden = open_root and any(
        block.top_level and not block.closed
        and section.content_span.start <= block.span.start
        < section.content_span.end
        for block in record.document.fenced_blocks
    )
    if valid_count < spec.min_items and not hidden:
        issues.append(_finding(
            _VERIFICATION, "VERIFICATION-MIN",
            f"Expected at least {spec.min_items} valid condition(s); "
            f"observed {valid_count}.",
            anchor, origins, field=spec.section,
        ))
    reason = ("An unfinished root fence may conceal further conditions."
              if hidden else None)
    return StructureCheckResult(_VERIFICATION, tuple(issues), reason)


def _content_checks(
    schema: DocumentSchemaSnapshot, record: DocumentRecord,
) -> tuple[StructureCheckResult, ...]:
    """Apply local content rules without guessing an unresolved contract."""
    open_root = _open_root_fence(record)
    if record.project_document_name:
        contract = schema.project_document
        return (_turtle_check(
            contract.ontology, contract.origin, record, open_root=open_root,
        ),)
    if record.metadata is None:
        return tuple(StructureCheckResult(
            rule, incomplete_reason="No single usable metadata mapping.",
        ) for rule in _CONTENT_RULES)
    title = _title_check(schema, record, open_root=open_root)
    category = record.declared_type
    if category is None:
        return (title,) + tuple(StructureCheckResult(
            rule, incomplete_reason="No resolved document category.",
        ) for rule in (_SECTIONS, _TURTLE, _VERIFICATION))
    checks = [
        title,
        _sections_check(category, record, open_root=open_root),
        _turtle_check(category.ontology, category.origin, record,
                      open_root=open_root),
    ]
    verification = _verification_check(category, record, open_root=open_root)
    if verification is not None:
        checks.append(verification)
    return tuple(checks)
