"""Load version-3 normative document contracts (DS-01–16)."""
from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path
from types import MappingProxyType
from typing import Any, NoReturn

import yaml
from ddta_markdown import MarkdownDocument, SourceSpan, parse_file
from ddta_yaml import load_yaml

from .path_rules import is_portable_component
from .schema_models import (
    CommonSchema, DocumentSchemaError, DocumentSchemaSnapshot,
    DocumentTypeSchema, GeneratedIdentity, IdentityGenerationGroup,
    IdentityGenerationSchema, IdentitySchema,
    MetadataField, NatureSchema, OntologySchema, ParentSchema,
    PerspectiveSchema, ProjectDocumentSchema,
    SchemaOrigin, SectionsSchema, VerificationSchema,
)

SCHEMA_INFO = 'yaml ddta-document-schema'
SCHEMA_VERSION = 3



class _RecordReader:
    """Validate primitive values with a common, block-local error location."""

    def __init__(self, origin: SchemaOrigin) -> None:
        """Bind helpers to the normative declaration being interpreted."""
        self.origin = origin

    def fail(self, field: str, message: str) -> NoReturn:
        """Reject the contract with block provenance (DS-03, DS-06)."""
        raise DocumentSchemaError(message, self.origin, field)

    def mapping(self, value: Any, field: str, required: tuple[str, ...] = (),
                optional: tuple[str, ...] = ()) -> dict[str, Any]:
        """Check required and permitted keys of a fixed-shape mapping."""
        if not isinstance(value, dict):
            self.fail(field, 'Expected a mapping')
        missing = set(required) - value.keys()
        unknown = value.keys() - set(required) - set(optional)
        if missing or unknown:
            self.fail(field, f'Missing keys: {sorted(missing)}; '
                      f'unknown keys: {sorted(unknown)}')
        return value

    def string(self, value: Any, field: str) -> str:
        """Require a nonempty string without leading or trailing whitespace."""
        if (not isinstance(value, str) or not value
                or value != value.strip() or '\n' in value or '\r' in value):
            self.fail(field, 'Expected a nonempty, trimmed string')
        return value

    def boolean(self, value: Any, field: str) -> bool:
        """Require a YAML boolean, not an integer or string."""
        if type(value) is not bool:
            self.fail(field, 'Expected a boolean')
        return value

    def integer(self, value: Any, field: str) -> int:
        """Require a nonnegative integer, excluding booleans."""
        if type(value) is not int or value < 0:
            self.fail(field, 'Expected a nonnegative integer')
        return value

    def strings(self, value: Any, field: str) -> tuple[str, ...]:
        """Read an ordered list of unique strings."""
        if not isinstance(value, list):
            self.fail(field, 'Expected a list')
        items = tuple(self.string(item, field) for item in value)
        if len(items) != len(set(items)):
            self.fail(field, 'Duplicate list entries')
        return items

    def pattern(self, value: Any, field: str) -> re.Pattern[str]:
        """Compile the declared expression, rejecting invalid syntax."""
        expression = self.string(value, field)
        try:
            return re.compile(expression)
        except re.error as exc:
            self.fail(field, f'Invalid regular expression: {exc}')

    def segment(self, value: Any, field: str) -> str:
        """Require one portable, literal filesystem component."""
        name = self.string(value, field)
        if not is_portable_component(name):
            self.fail(field, 'Expected one portable path component')
        return name


def _read_common(data: dict[str, Any], r: _RecordReader) -> CommonSchema:
    """Validate the common metadata vocabulary and language version."""
    # Reject an unsupported language version before interpreting its shape.
    version = r.integer(data.get('version'), 'version')
    if version != SCHEMA_VERSION:
        r.fail('version', f'Unsupported version {version}')
    r.mapping(data, 'common', ('record', 'version', 'metadata',
                              'additionalMetadata', 'natures',
                              'perspectives'))
    raw = data['metadata']
    if not isinstance(raw, dict):
        r.fail('metadata', 'Expected a mapping')
    fields: dict[str, MetadataField] = {}
    for name, value in raw.items():
        field = f'metadata.{r.string(name, "metadata key")}'
        spec = r.mapping(value, field, ('type',),
                         ('required', 'allowedValues', 'uniqueItems'))
        kind = r.string(spec['type'], field + '.type')
        if kind not in ('string', 'documentReference',
                        'documentReferenceList'):
            r.fail(field + '.type', f'Unsupported type {kind!r}')
        if name == 'parent' and 'required' in spec:
            r.fail(field, 'Parent requirement is defined by hierarchy')
        if name != 'parent' and 'required' not in spec:
            r.fail(field, 'Missing required flag')
        required = (r.boolean(spec['required'], field + '.required')
                    if 'required' in spec else None)
        values = None
        if 'allowedValues' in spec:
            values = r.strings(spec['allowedValues'], field + '.allowedValues')
            if kind != 'string' or not values:
                r.fail(field,
                       'allowedValues requires a nonempty string domain')
        unique = None
        if 'uniqueItems' in spec:
            unique = r.boolean(spec['uniqueItems'], field + '.uniqueItems')
            if kind != 'documentReferenceList':
                r.fail(field, 'uniqueItems requires a reference list')
        fields[name] = MetadataField(kind, required, values, unique)
    roles = {'id': 'string', 'title': 'string', 'status': 'string',
             'parent': 'documentReference',
             'dependsOn': 'documentReferenceList'}
    for name, kind in roles.items():
        if name not in fields or fields[name].type != kind:
            r.fail(f'metadata.{name}', f'Required role of type {kind}')
    for name in ('id', 'title', 'status'):
        if not fields[name].required:
            r.fail(f'metadata.{name}', 'Mandatory common role')
    if fields['status'].allowed_values is None:
        r.fail('metadata.status', 'Expected declared status values')
    additional = r.boolean(data['additionalMetadata'], 'additionalMetadata')
    if additional:
        r.fail('additionalMetadata', 'Open metadata is not supported in v3')
    natures = r.strings(data['natures'], 'natures')
    if not natures:
        r.fail('natures', 'Expected a nonempty nature domain')
    perspectives = _read_perspectives(data['perspectives'], natures, r)
    return CommonSchema(
        version, MappingProxyType(fields), additional, natures,
        MappingProxyType(perspectives), r.origin,
    )


def _read_perspectives(
    value: Any, natures: tuple[str, ...], r: _RecordReader,
) -> dict[str, PerspectiveSchema]:
    """Read named presentation policies over the common nature domain."""
    if not isinstance(value, dict) or not value:
        r.fail('perspectives', 'Expected a nonempty mapping')
    result: dict[str, PerspectiveSchema] = {}
    for key, raw in value.items():
        name = r.string(key, 'perspectives key')
        field = f'perspectives.{name}'
        data = r.mapping(raw, field, (
            'primaryNatures', 'ancestorContext', 'includeUnresolved',
        ))
        primary = data['primaryNatures']
        admitted = None
        if primary != 'all':
            admitted = r.strings(primary, field + '.primaryNatures')
            if not admitted or not set(admitted).issubset(natures):
                r.fail(field + '.primaryNatures',
                       'Expected nonempty list of declared natures or all')
        result[name] = PerspectiveSchema(
            admitted,
            r.boolean(data['ancestorContext'], field + '.ancestorContext'),
            r.boolean(data['includeUnresolved'], field + '.includeUnresolved'),
            r.origin,
        )
    return result


# Bound explicit enumeration without attempting regex inversion.
_MAX_GENERATED_IDENTITIES = 10_000
_MAX_GENERATION_WIDTH = 9


def _read_generation(value: Any, r: _RecordReader) -> IdentityGenerationSchema:
    """Interpret a finite construction rule, not arbitrary formatting code."""
    field = 'identity.generation'
    data = r.mapping(value, field, ('template', 'first', 'last', 'width'),
                     ('variants',))
    template = r.string(data['template'], field + '.template')
    first = r.integer(data['first'], field + '.first')
    last = r.integer(data['last'], field + '.last')
    width = r.integer(data['width'], field + '.width')
    variants: tuple[str, ...] = ()
    if 'variants' in data:
        variants = r.strings(data['variants'], field + '.variants')
        if not variants or any(not re.fullmatch(r'[A-Za-z0-9_-]+', item)
                               for item in variants):
            r.fail(field + '.variants', 'Expected nonempty portable variants')
    # Only the two supported tokens and portable literal characters.
    literal = template.replace('{number}', '').replace('{variant}', '')
    if (template.count('{number}') != 1
            or template.count('{variant}') != int(bool(variants))
            or not re.fullmatch(r'[A-Za-z0-9_-]*', literal)):
        r.fail(field + '.template', 'Unsupported identifier template')
    if not 1 <= width <= _MAX_GENERATION_WIDTH:
        r.fail(field + '.width', 'Expected width from 1 to 9')
    if last < first or last >= 10 ** width:
        r.fail(field, 'Invalid ordinal range for declared width')
    if (last - first + 1) * max(1, len(variants)) > _MAX_GENERATED_IDENTITIES:
        r.fail(field, 'Generation domain exceeds 10,000 identifiers')
    return IdentityGenerationSchema(template, first, last, width, variants)


def _read_identity(value: Any, r: _RecordReader) -> IdentitySchema:
    """Compile identity and sequence patterns; validate layout templates."""
    data = r.mapping(value, 'identity', ('pattern', 'filename', 'directory'),
                     ('sequenceKeyPattern', 'generation'))
    pattern = r.pattern(data['pattern'], 'identity.pattern')
    if pattern.fullmatch('') is not None:
        r.fail('identity.pattern', 'An empty identifier is not admissible')
    filename = r.string(data['filename'], 'identity.filename')
    if filename != '{id}.md':
        r.fail('identity.filename', 'Only {id}.md is supported in v3')
    directory = r.segment(data['directory'], 'identity.directory')
    sequence = None
    if 'sequenceKeyPattern' in data:
        sequence = r.pattern(data['sequenceKeyPattern'],
                             'identity.sequenceKeyPattern')
        if sequence.groups != 1:
            r.fail('identity.sequenceKeyPattern',
                   'Expected exactly one capture group')
    generation = (_read_generation(data['generation'], r)
                  if 'generation' in data else None)
    return IdentitySchema(pattern, filename, directory, sequence, r.origin,
                          generation)


def _read_parent(value: Any, r: _RecordReader) -> ParentSchema:
    """Read allowed parent categories without category-specific branches."""
    hierarchy = r.mapping(value, 'hierarchy', ('parent',))
    data = r.mapping(hierarchy['parent'], 'hierarchy.parent', ('allowed',),
                     ('required', 'categories'))
    allowed = r.boolean(data['allowed'], 'hierarchy.parent.allowed')
    if not allowed:
        if set(data) != {'allowed'}:
            r.fail('hierarchy.parent',
                   'Forbidden parent cannot have other rules')
        return ParentSchema(False, False, ())
    r.mapping(data, 'hierarchy.parent', ('allowed', 'required', 'categories'))
    required = r.boolean(data['required'], 'hierarchy.parent.required')
    categories = r.strings(data['categories'], 'hierarchy.parent.categories')
    if not categories:
        r.fail('hierarchy.parent.categories', 'Expected at least one category')
    return ParentSchema(True, required, categories)


def _read_nature(
    value: Any, identity: IdentitySchema, parent: ParentSchema,
    natures: tuple[str, ...], r: _RecordReader,
) -> NatureSchema:
    """Read one supported rule without category-specific branches."""
    data = r.mapping(value, 'nature', ('mode',), ('value', 'group', 'values'))
    mode = r.string(data['mode'], 'nature.mode')
    if mode == 'fixed':
        r.mapping(data, 'nature', ('mode', 'value'))
        nature = r.string(data['value'], 'nature.value')
        if nature not in natures:
            r.fail('nature.value', 'Unknown declared nature')
        return NatureSchema('fixed', value=nature)
    if mode == 'identityGroup':
        r.mapping(data, 'nature', ('mode', 'group', 'values'))
        group = r.string(data['group'], 'nature.group')
        if group not in identity.pattern.groupindex:
            r.fail('nature.group', 'No such named identity capture group')
        raw = data['values']
        if not isinstance(raw, dict) or not raw:
            r.fail('nature.values', 'Expected a nonempty mapping')
        values: dict[str, str] = {}
        for key, item in raw.items():
            label = r.string(key, 'nature.values key')
            nature = r.string(item, f'nature.values.{label}')
            if nature not in natures:
                r.fail(f'nature.values.{label}', 'Unknown declared nature')
            values[label] = nature
        return NatureSchema(
            'identityGroup', group=group, values=MappingProxyType(values),
        )
    if mode == 'inheritParent':
        r.mapping(data, 'nature', ('mode',))
        if not parent.allowed:
            r.fail('nature.mode', 'Inheritance requires an allowed parent')
        return NatureSchema('inheritParent')
    r.fail('nature.mode', f'Unsupported nature mode {mode!r}')


def _read_sections(value: Any, r: _RecordReader) -> SectionsSchema:
    """Acquire section names and reject conflicting membership rules."""
    data = r.mapping(value, 'sections',
                     ('required', 'optional', 'additionalSections'))
    required = r.strings(data['required'], 'sections.required')
    optional = r.strings(data['optional'], 'sections.optional')
    if set(required) & set(optional):
        r.fail('sections', 'Required and optional sections overlap')
    additional = r.boolean(data['additionalSections'],
                           'sections.additionalSections')
    return SectionsSchema(required, optional, additional)


def _read_ontology(value: Any, r: _RecordReader) -> OntologySchema:
    """Check the presence policy for Turtle without parsing project RDF."""
    data = r.mapping(value, 'ontology', ('allowed',), ('required',))
    allowed = r.boolean(data['allowed'], 'ontology.allowed')
    if allowed and 'required' not in data:
        r.fail('ontology.required', 'Missing required flag')
    required = r.boolean(data.get('required', False), 'ontology.required')
    if required and not allowed:
        r.fail('ontology', 'Turtle cannot be both forbidden and required')
    return OntologySchema(allowed, required)


def _read_verification(value: Any, sections: SectionsSchema,
                       r: _RecordReader) -> VerificationSchema:
    """Read the verification contract and resolve its section reference."""
    data = r.mapping(value, 'verification', ('section', 'identifierPattern',
                     'minItems', 'uniqueIdentifiers', 'referenceFormat'))
    section = r.string(data['section'], 'verification.section')
    minimum = r.integer(data['minItems'], 'verification.minItems')
    if section not in sections.required + sections.optional:
        r.fail('verification.section', 'Section is not declared')
    if minimum and section not in sections.required:
        r.fail('verification.section',
               'Positive minimum requires a mandatory section')
    pattern = r.pattern(data['identifierPattern'],
                        'verification.identifierPattern')
    if pattern.fullmatch('') is not None:
        r.fail('verification.identifierPattern',
               'Empty identifier is not admissible')
    unique = r.boolean(data['uniqueIdentifiers'],
                       'verification.uniqueIdentifiers')
    reference = r.string(data['referenceFormat'],
                         'verification.referenceFormat')
    if reference != '{id}:{verificationId}':
        r.fail('verification.referenceFormat',
               'Unsupported reference format in v3')
    return VerificationSchema(section, pattern, minimum, unique, reference)


def _read_category(data: dict[str, Any], common: CommonSchema,
                   r: _RecordReader) -> DocumentTypeSchema:
    """Resolve inherited field requirements once for all consumers (DS-04)."""
    r.mapping(data, 'documentType',
              ('record', 'category', 'extends', 'identity', 'hierarchy',
               'sections', 'ontology', 'nature'), ('verification',))
    category = r.string(data['category'], 'category')
    if data['extends'] != 'common':
        r.fail('extends', 'Expected the common contract')
    identity = _read_identity(data['identity'], r)
    parent = _read_parent(data['hierarchy'], r)
    nature = _read_nature(data['nature'], identity, parent, common.natures, r)
    sections = _read_sections(data['sections'], r)
    ontology = _read_ontology(data['ontology'], r)
    verification = None
    if 'verification' in data:
        verification = _read_verification(data['verification'], sections, r)
    fields = dict(common.metadata)
    if parent.allowed:
        fields['parent'] = replace(fields['parent'], required=parent.required)
    else:
        del fields['parent']
    return DocumentTypeSchema(category, identity, MappingProxyType(fields),
                              common.additional_metadata, parent, sections,
                              ontology, verification, r.origin, common.origin,
                              nature)


def _read_project(data: dict[str, Any],
                  r: _RecordReader) -> ProjectDocumentSchema:
    """Interpret the distinct project-root document contract."""
    r.mapping(data, 'projectDocument', ('record', 'identity', 'cardinality',
                                      'metadata', 'sections', 'ontology'))
    identity = r.mapping(data['identity'], 'identity',
                         ('filename', 'location'))
    filename = r.segment(identity['filename'], 'identity.filename')
    if not filename.endswith('.md') or identity['location'] != 'projectRoot':
        r.fail('identity', 'Expected a Markdown filename at projectRoot')
    counts = r.mapping(data['cardinality'], 'cardinality', ('min', 'max'))
    minimum = r.integer(counts['min'], 'cardinality.min')
    maximum = r.integer(counts['max'], 'cardinality.max')
    if maximum != 1 or minimum > maximum:
        r.fail('cardinality',
               'Expected a consistent fixed-file cardinality, max 1')
    metadata = r.mapping(data['metadata'], 'metadata', ('allowed',))
    sections = r.mapping(data['sections'], 'sections', ('additionalSections',))
    allowed = r.boolean(metadata['allowed'], 'metadata.allowed')
    additional = r.boolean(sections['additionalSections'],
                           'sections.additionalSections')
    ontology = _read_ontology(data['ontology'], r)
    if allowed or not additional or ontology.allowed:
        r.fail('projectDocument',
               'v3 supports a discursive project document only')
    return ProjectDocumentSchema(filename, 'projectRoot', minimum, maximum,
                                 allowed, SectionsSchema((), (), additional),
                                 ontology, r.origin)


def _reaching_categories(
    categories: dict[str, DocumentTypeSchema], anchors: set[str],
) -> set[str]:
    """Find categories with a possible finite parent route to an anchor."""
    reachable = set(anchors)
    while True:
        expanded = reachable | {
            name for name, item in categories.items()
            if reachable.intersection(item.parent.categories)
        }
        if expanded == reachable:
            return reachable
        reachable = expanded


def _check_categories(categories: dict[str, DocumentTypeSchema]) -> None:
    """Resolve category references and reject detectable ambiguity (DS-05)."""
    patterns: set[str] = set()
    directories: set[str] = set()
    names: set[str] = set()
    for name, schema in categories.items():
        r = _RecordReader(schema.origin)
        unknown = set(schema.parent.categories) - categories.keys()
        if unknown:
            r.fail('hierarchy.parent.categories',
                   f'Unknown categories: {sorted(unknown)}')
        if name.casefold() in names:
            r.fail('category', 'Case-insensitive category collision')
        if schema.identity.pattern.pattern in patterns:
            r.fail('identity.pattern', 'Duplicate category identity pattern')
        directory = schema.identity.directory.casefold()
        if directory in directories:
            r.fail('identity.directory', 'Category directory collision')
        patterns.add(schema.identity.pattern.pattern)
        directories.add(directory)
        names.add(name.casefold())
    # A required-parent category needs a possible finite path to a root.
    # This is not a prohibition on recursive category definitions: optional
    # parents or alternative routes to a root make such schemas realizable.
    reachable = _reaching_categories(
        categories, {name for name, item in categories.items()
                     if not item.parent.required},
    )
    for name, item in categories.items():
        if name not in reachable:
            _RecordReader(item.origin).fail(
                'hierarchy.parent.categories',
                'No possible finite parent path to a root',
            )

    # A category inheriting nature must have at least one possible route
    # to a category whose nature is locally determined. This does not
    # guarantee that a concrete project's parent chain is resolvable.
    local = _reaching_categories(
        categories, {name for name, item in categories.items()
                     if item.nature.mode != 'inheritParent'},
    )
    for name, item in categories.items():
        if name not in local:
            _RecordReader(item.origin).fail(
                'nature.mode',
                'No possible finite parent path to a local nature',
            )


def load_schema_document(document: MarkdownDocument) -> DocumentSchemaSnapshot:
    """Load all normative records from an existing Markdown snapshot.

    Args:
        document: Original Markdown acquisition, including source positions.

    Returns:
        Fully resolved, immutable version-3 contract snapshot.

    Raises:
        DocumentSchemaError: Invalid, incompatible or unsupported contract.

    References:
        DS-01–16; DDTA_DOCUMENTATION.md sections 3–7, 9–10 and 13.
    """
    common = None
    project = None
    records: list[tuple[dict[str, Any], _RecordReader]] = []
    for block in document.find_fenced_blocks(info=SCHEMA_INFO):
        r = _RecordReader(SchemaOrigin(document.source_id, block.span))
        if not block.closed or not block.top_level:
            r.fail('record', 'Expected a closed, top-level normative fence')
        try:
            data = load_yaml(block.content, key_policy='string', eager=True)
        except (ValueError, yaml.YAMLError) as exc:
            raise DocumentSchemaError(str(exc), r.origin, 'YAML') from exc
        if not isinstance(data, dict):
            r.fail('record', 'Expected a YAML mapping')
        record = r.string(data.get('record'), 'record')
        if record == 'common':
            if common is not None:
                r.fail('record', 'Duplicate common record')
            common = _read_common(data, r)
        elif record == 'projectDocument':
            if project is not None:
                r.fail('record', 'Duplicate projectDocument record')
            project = _read_project(data, r)
        elif record == 'documentType':
            records.append((data, r))
        else:
            r.fail('record', f'Unsupported record {record!r}')
    if common is None or project is None or not records:
        raise DocumentSchemaError(
            'Missing common, projectDocument or documentType record',
            SchemaOrigin(document.source_id,
                         SourceSpan(0, len(document.source))),
            'record',
        )
    categories: dict[str, DocumentTypeSchema] = {}
    for data, r in records:
        schema = _read_category(data, common, r)
        if schema.category in categories:
            r.fail('category', 'Duplicate category')
        categories[schema.category] = schema
    _check_categories(categories)
    return DocumentSchemaSnapshot(
        document, common, MappingProxyType(categories), project,
    )


def load_schema_file(path: str | Path) -> DocumentSchemaSnapshot:
    """Acquire the UTF-8 guide once and delegate to the snapshot facade.

    Args:
        path: Path to the normative Markdown guide.

    Returns:
        Resolved snapshot, identical in semantics to in-memory loading.

    Raises:
        OSError: Source could not be read.
        UnicodeDecodeError: Source is not UTF-8.
        DocumentSchemaError: Contract is invalid or unsupported.
    """
    return load_schema_document(parse_file(path))


def generation_domain(
    schema: DocumentSchemaSnapshot, category: str,
) -> tuple[IdentityGenerationGroup, ...]:
    """Qualify the finite identifier domain for an ordinary category.

    Args:
        schema: Normative snapshot, including all category patterns.
        category: Category declared in the snapshot.

    Returns:
        Ordinal groups in increasing order; empty tuple for a manual-only
        category. Alternatives preserve the declared variant order.

    Raises:
        KeyError: Unknown category.
        DocumentSchemaError: A generated identifier lacks valid, unambiguous
            identity, portable layout, local nature or consistent sequence key.

    References:
        DS-15, DS-16. No project index, allocation or file access is involved.
    """
    contract = schema.categories[category]
    identity = contract.identity
    rule = identity.generation
    if rule is None:
        return ()
    field = 'identity.generation'
    reader = _RecordReader(identity.origin)
    groups: list[IdentityGenerationGroup] = []
    used_keys: set[str] = set()
    used_names: set[str] = set()
    variants: tuple[str | None, ...] = rule.variants or (None,)
    for number in range(rule.first, rule.last + 1):
        identifiers: list[GeneratedIdentity] = []
        keys: set[str] = set()
        for variant in variants:
            identifier = rule.template.replace(
                '{number}', str(number).zfill(rule.width))
            if variant is not None:
                identifier = identifier.replace('{variant}', variant)
            if len(identifier) + len('.md') > 255:
                reader.fail(field, 'Generated filename exceeds 255 characters')
            reader.segment(identifier + '.md', field)
            if (identifier + '.md').casefold() == (
                schema.project_document.filename.casefold()
            ):
                raise DocumentSchemaError(
                    'Generated filename conflicts with the project document',
                    identity.origin, field,
                    related_origins=(schema.project_document.origin,),
                )
            if not identity.matches(identifier):
                reader.fail(field,
                            f'Generated ID does not match: {identifier!r}')
            if schema.category_for_id(identifier) is not contract:
                reader.fail(field,
                            f'Unexpected category for {identifier!r}')
            # A local rule must be usable; inherited nature needs a parent
            # and is deliberately not resolved by the schema service.
            contract.local_nature(identifier)
            name = identifier.casefold()
            if name in used_names:
                reader.fail(field, f'Conflicting generated ID: {identifier!r}')
            used_names.add(name)
            keys.add(identity.sequence_key(identifier))
            identifiers.append(GeneratedIdentity(identifier, variant))
        if len(keys) != 1:
            reader.fail(field, f'Variants do not share the key for {number}')
        key = next(iter(keys))
        if key in used_keys:
            reader.fail(field, f'Repeated sequence key: {key!r}')
        used_keys.add(key)
        groups.append(IdentityGenerationGroup(number, key, tuple(identifiers)))
    return tuple(groups)
