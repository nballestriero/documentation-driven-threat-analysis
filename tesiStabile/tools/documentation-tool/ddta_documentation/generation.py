"""Construct Markdown drafts directly from the normative contracts."""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence

import yaml
from ddta_markdown import parse_text

from .document import acquire_document
from .generation_models import DocumentDraft, DocumentGenerationError
from .metadata_rules import metadata_violations
from .path_rules import is_portable_component
from .schema_models import (
    DocumentSchemaError, DocumentSchemaSnapshot, DocumentTypeSchema,
    SchemaOrigin, SectionsSchema,
)


def _heading(
    name: str, level: int, field: str, *, origin: SchemaOrigin | None = None,
) -> str:
    """Represent an exact, single-line written heading without repair."""
    valid = (isinstance(name, str) and bool(name)
             and name == name.strip() and name.splitlines() == [name]
             and not any(
                 (ord(c) < 32 and c != "\t") or 127 <= ord(c) < 160
                 or 0xD800 <= ord(c) <= 0xDFFF for c in name
             ))
    if not valid:
        message = "Expected a nonempty, exact single-line heading"
        if origin is not None:
            raise DocumentSchemaError(message, origin, field)
        raise DocumentGenerationError("HEADING", field, message)
    marker = "#" * level
    # Explicit closing marker preserves a literal hash at the end of the
    # written title, including a title consisting entirely of hashes.
    suffix = " " + marker if name.endswith("#") else ""
    return f"{marker} {name}{suffix}"


def _selection(values: Sequence[str], field: str) -> tuple[str, ...]:
    """Detach caller choices and reject ambiguous or repeated selections."""
    # An unordered collection would make additional heading order unstable.
    if isinstance(values, (str, bytes)) or not isinstance(values, Sequence):
        raise DocumentGenerationError(
            "SECTIONS", field, "Expected an ordered sequence of names",
        )
    selected = tuple(values)
    if any(not isinstance(value, str) for value in selected):
        raise DocumentGenerationError(
            "SECTIONS", field, "Section names must be strings",
        )
    if len(set(selected)) != len(selected):
        raise DocumentGenerationError(
            "SECTIONS", field, "Repeated section selection",
        )
    return selected


def _sections(
    spec: SectionsSchema, origin: SchemaOrigin,
    optional_sections: Sequence[str], additional_sections: Sequence[str],
) -> tuple[tuple[str, str], ...]:
    """Return exact names/renderings in declared and explicit caller order."""
    optional = _selection(optional_sections, "optional_sections")
    additional = _selection(additional_sections, "additional_sections")
    if set(optional) - set(spec.optional):
        raise DocumentGenerationError(
            "SECTIONS", "optional_sections", "Selection is not optional",
        )
    if additional and not spec.additional_sections:
        raise DocumentGenerationError(
            "SECTIONS", "additional_sections", "Additional sections forbidden",
        )
    if set(additional) & set(spec.required + spec.optional):
        raise DocumentGenerationError(
            "SECTIONS", "additional_sections", "Section already declared",
        )
    names = spec.required + tuple(
        name for name in spec.optional if name in optional
    )
    return tuple((name, _heading(name, 2, "sections", origin=origin))
                 for name in names) + tuple(
        (name, _heading(name, 2, "additional_sections"))
        for name in additional
    )


def _metadata(
    schema: DocumentSchemaSnapshot, contract: DocumentTypeSchema,
    supplied: Mapping[str, object],
) -> dict[str, object]:
    """Prepare immutable-compatible values and apply shared metadata rules."""
    if not isinstance(supplied, Mapping) or any(
        not isinstance(key, str) for key in supplied
    ):
        raise DocumentGenerationError(
            "METADATA", "metadata", "Expected a mapping with string keys",
        )
    prepared = {
        key: tuple(value) if isinstance(value, list) else value
        for key, value in supplied.items()
    }
    violations = metadata_violations(
        schema, contract.metadata, prepared,
        additional_metadata=contract.additional_metadata,
    )
    if violations:
        raise DocumentGenerationError(
            "METADATA", violations[0].field, violations[0].message,
            violations=violations,
        )
    # The supported v3 language has only strings and reference lists and
    # forbids undeclared fields. Preserve the normative metadata order.
    return {key: prepared[key] for key in contract.metadata if key in prepared}


def _metadata_fence(values: Mapping[str, object]) -> str:
    """Serialize metadata with PyYAML and pick a non-conflicting fence."""
    writable = {
        key: list(value) if isinstance(value, tuple) else value
        for key, value in values.items()
    }
    try:
        content = yaml.safe_dump(
            writable, sort_keys=False, allow_unicode=True,
            default_flow_style=False,
        )
    except yaml.YAMLError as exc:
        raise DocumentGenerationError(
            "METADATA", "metadata", "Cannot serialize supplied metadata",
        ) from exc
    # Choose a delimiter longer than any run in the serialized text,
    # including arbitrary user-supplied scalar contents.
    width = max((len(run) for run in re.findall(r"`+", content)), default=0)
    fence = "`" * max(3, width + 1)
    return f"{fence}yaml ddta-document\n{content}{fence}"


def _draft(
    schema: DocumentSchemaSnapshot, project_path: str, markdown: str,
    expected_headings: tuple[tuple[int, str], ...],
    metadata: Mapping[str, object] | None, *, turtle: bool,
    contract: DocumentTypeSchema | None,
) -> DocumentDraft:
    """Acquire the generated revision once and check exact round-trip facts."""
    document = parse_text(markdown)
    actual_headings = tuple(
        (item.level, item.title) for item in document.headings
        if not item.context
    )
    if actual_headings != expected_headings or len(document.headings) != len(
        expected_headings
    ):
        raise DocumentGenerationError(
            "ROUNDTRIP", "headings", "Cannot represent exact heading sequence",
        )
    record = acquire_document(schema, document, project_path=project_path)
    if (record.metadata != metadata
            or len(record.metadata_blocks) != int(metadata is not None)
            or record.declared_type is not contract
            or record.project_document_name != (contract is None)):
        raise DocumentGenerationError(
            "ROUNDTRIP", "metadata", "Cannot represent exact metadata and ID",
        )
    blocks = record.turtle_blocks
    if len(blocks) != int(turtle) or any(
        not block.closed or not block.top_level or block.info != "turtle"
        or block.content for block in blocks
    ):
        raise DocumentGenerationError(
            "ROUNDTRIP", "turtle", "Cannot represent exact Turtle skeleton",
        )
    return DocumentDraft(schema, record)


def generate_document(
    schema: DocumentSchemaSnapshot, category: str, *,
    metadata: Mapping[str, object],
    optional_sections: Sequence[str] = (),
    additional_sections: Sequence[str] = (),
    include_turtle: bool | None = None,
) -> DocumentDraft:
    """Construct an ordinary document skeleton from explicit author inputs.

    Args:
        schema: Current normative schema snapshot.
        category: Exact declared ordinary category.
        metadata: Explicit metadata, including chosen ID, title and status.
        optional_sections: Explicit selected declared optional sections.
        additional_sections: Free section names, only when allowed.
        include_turtle: None follows requirement; True explicitly requests
            the fence; False explicitly omits it when permitted.

    Returns:
        Immutable in-memory Markdown, proposed project path and acquisition.

    Raises:
        KeyError: Unknown ordinary category.
        DocumentGenerationError: Invalid or unrepresentable request.
        DocumentSchemaError: Incoherent normative contract on concrete use.

    Notes:
        No ID assignment, project discovery, relationship validation, RDF
        parsing, content invention, file creation or overwrite is performed.
        Empty Verification remains incomplete when a minimum is declared.

    References:
        DG-08–15, DV-S03, DS-04, DS-15–16.
    """
    contract = schema.categories[category]
    values = _metadata(schema, contract, metadata)
    identifier = values["id"]
    title = values["title"]
    assert isinstance(identifier, str) and isinstance(title, str)
    if schema.category_for_id(identifier) is not contract:
        raise DocumentGenerationError(
            "IDENTITY", "id",
            "Identifier does not match the requested category",
        )
    contract.identity.sequence_key(identifier)
    contract.local_nature(identifier)
    filename = contract.identity.filename.replace("{id}", identifier)
    special_name = schema.project_document.filename.casefold()
    if (not is_portable_component(filename)
            or filename.casefold() == special_name):
        raise DocumentGenerationError(
            "PATH", "id",
            "Identifier does not yield a portable ordinary filename",
        )
    project_path = f"{contract.identity.directory}/{filename}"
    if include_turtle is not None and type(include_turtle) is not bool:
        raise DocumentGenerationError(
            "TURTLE", "include_turtle", "Expected a boolean or None",
        )
    turtle = (contract.ontology.required if include_turtle is None
              else include_turtle)
    if ((turtle and not contract.ontology.allowed)
            or (not turtle and contract.ontology.required)):
        raise DocumentGenerationError(
            "TURTLE", "include_turtle",
            "Conflicts with the declared Turtle policy",
        )

    heading = _heading(title, 1, "title")
    sections = _sections(
        contract.sections, contract.origin,
        optional_sections, additional_sections,
    )
    parts = [_metadata_fence(values), heading]
    if turtle:
        parts.append("```turtle\n```")
    parts.extend(rendered for _, rendered in sections)
    markdown = "\n\n".join(parts) + "\n"
    return _draft(
        schema, project_path, markdown,
        ((1, title),) + tuple((2, name) for name, _ in sections),
        values, turtle=turtle, contract=contract,
    )


def generate_project_document(
    schema: DocumentSchemaSnapshot, *, title: str,
    sections: Sequence[str] = (),
) -> DocumentDraft:
    """Construct the distinct fixed-name, discursive project document.

    Args:
        schema: Current normative snapshot with the special contract.
        title: Explicit author-supplied written H1.
        sections: Explicit free H2 names in author order.

    Returns:
        Immutable draft without metadata, ID, Turtle or invented prose.

    Raises:
        DocumentGenerationError: Invalid or unrepresentable heading choices.

    References:
        DG-09, DG-12–15.
    """
    contract = schema.project_document
    heading = _heading(title, 1, "title")
    selected = _sections(contract.sections, contract.origin, (), sections)
    markdown = "\n\n".join(
        [heading] + [rendered for _, rendered in selected],
    ) + "\n"
    return _draft(
        schema, contract.filename, markdown,
        ((1, title),) + tuple((2, name) for name, _ in selected),
        None, turtle=False, contract=None,
    )
