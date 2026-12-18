"""Acceptance and rejection tests for the normative schema loader (DS-01–10)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path
import unittest
from unittest.mock import patch

from ddta_markdown import parse_file, parse_text
from ddta_documentation import (
    DocumentSchemaError, DocumentSchemaSnapshot, load_schema_document,
    load_schema_file,
)

GUIDE = Path(__file__).resolve().parents[1] / 'docs' / 'DDTA_DOCUMENTATION.md'
INFO = 'yaml ddta-document-schema'


def fence(content: str) -> str:
    """Wrap one synthetic normative declaration in a Markdown fence."""
    return f'\n```{INFO}\n{content.rstrip()}\n```\n'


class SchemaTests(unittest.TestCase):
    """Verify the real guide and deliberate variations of its contracts."""

    @classmethod
    def setUpClass(cls) -> None:
        """Read the canonical specification, not a copied normative fixture."""
        cls.document = parse_file(GUIDE)
        cls.source = cls.document.source
        cls.snapshot = load_schema_document(cls.document)
        cls.blocks = cls.document.find_fenced_blocks(info=INFO)
        cls.mr = next(b.content for b in cls.blocks if 'category: MR\n' in b.content)

    def load(self, source: str) -> DocumentSchemaSnapshot:
        """Load a synthetic source with a traceable in-memory identity."""
        return load_schema_document(parse_text(source, source_id='test:guide'))

    def reject(self, old: str, new: str, field: str) -> None:
        """Require a modified real contract to fail at the expected field."""
        # Mutations must work with both repository LF and Windows CRLF.
        eol = "\r\n" if "\r\n" in self.source else "\n"
        old = old.replace("\n", eol)
        new = new.replace("\n", eol)
        self.assertIn(old, self.source)
        with self.assertRaises(DocumentSchemaError) as caught:
            self.load(self.source.replace(old, new, 1))
        self.assertEqual(caught.exception.field, field)
        self.assertEqual(caught.exception.origin.source_id, 'test:guide')

    def test_real_guide(self) -> None:
        """DS-01–05: recognize all currently approved records (T01)."""
        self.assertEqual(self.snapshot.version, 3)
        self.assertEqual(set(self.snapshot.categories), {'MR', 'DEC', 'FR', 'SR'})
        self.assertEqual(len(self.blocks), 6)
        self.assertFalse(self.snapshot.common.additional_metadata)

    def test_file_equivalence(self) -> None:
        """DS-01: file and pre-acquired source share one interpretation (T02)."""
        self.assertEqual(load_schema_file(GUIDE), self.snapshot)
        with patch('ddta_documentation.schema.parse_file', side_effect=AssertionError):
            self.assertIs(load_schema_document(self.document).document, self.document)

    def test_order_independent(self) -> None:
        """DS-04: common and forward references can appear anywhere (T03)."""
        reversed_source = '\n'.join(fence(block.content) for block in reversed(self.blocks))
        schema = self.load(reversed_source)
        self.assertEqual(set(schema.categories), set(self.snapshot.categories))
        for name, item in schema.categories.items():
            self.assertEqual(item.metadata, self.snapshot.categories[name].metadata)
            self.assertEqual(item.parent, self.snapshot.categories[name].parent)

    def test_effective_fields(self) -> None:
        """DS-04: inherited metadata is resolved before use (T04)."""
        for name, category in self.snapshot.categories.items():
            self.assertEqual(category.metadata['status'].allowed_values,
                             ('approved', 'underReview'))
            self.assertFalse(category.metadata['dependsOn'].required)
            self.assertTrue(category.metadata['dependsOn'].unique_items)
            self.assertTrue(category.metadata['id'].required)
            if name == 'MR':
                self.assertNotIn('parent', category.metadata)
            else:
                self.assertTrue(category.metadata['parent'].required)
        self.assertIn('parent', self.snapshot.common.metadata)
        self.assertIsNone(self.snapshot.common.metadata['parent'].required)

    def test_identity_and_sequence(self) -> None:
        """DS-04: matching is complete and DEC progression is declarative (T05)."""
        dec = self.snapshot.categories['DEC'].identity
        for identifier in ('DEC-003-FUN', 'DEC-003-SEC'):
            self.assertEqual(dec.sequence_key(identifier), 'DEC-003')
            self.assertEqual(self.snapshot.category_for_id(identifier).category, 'DEC')
        for identifier in ('DEC-000-FUN', 'DEC-3-SEC', 'DEC-003-SEC\n', 'xDEC-003-FUN'):
            self.assertIsNone(self.snapshot.category_for_id(identifier))
            with self.assertRaises(ValueError):
                dec.sequence_key(identifier)
        self.assertEqual(self.snapshot.categories['MR'].identity.sequence_key('MR-001'), 'MR-001')

    def test_parent_rules(self) -> None:
        """DS-05: category relationships come from the guide (T06)."""
        expected = {'MR': (), 'DEC': ('MR',), 'FR': ('DEC',), 'SR': ('FR',)}
        for name, targets in expected.items():
            self.assertEqual(self.snapshot.categories[name].parent.categories, targets)

    def test_verification_and_sections(self) -> None:
        """DS-04: preserve verification and section contracts (T07)."""
        for name in ('FR', 'SR'):
            item = self.snapshot.categories[name]
            self.assertEqual(item.sections.required, ('Requirement', 'Verification'))
            self.assertEqual(item.sections.optional, ('Context', 'Constraints'))
            v = item.verification
            self.assertEqual(v.section, 'Verification')
            self.assertEqual(v.min_items, 1)
            self.assertTrue(v.unique_identifiers)
            self.assertIsNotNone(v.identifier_pattern.fullmatch('V01'))
            self.assertIsNone(v.identifier_pattern.fullmatch('V00'))
            self.assertEqual(v.reference_format, '{id}:{verificationId}')
        self.assertIsNone(self.snapshot.categories['MR'].verification)

    def test_project_contract(self) -> None:
        """DS-04: project framing is not an ordinary category (T08)."""
        project = self.snapshot.project_document
        self.assertEqual(project.filename, 'PROJECT_FRAMING.md')
        self.assertEqual(project.location, 'projectRoot')
        self.assertEqual((project.min_count, project.max_count), (1, 1))
        self.assertFalse(project.metadata_allowed)
        self.assertFalse(project.ontology.allowed)
        self.assertTrue(project.sections.additional_sections)

    def test_bad_yaml(self) -> None:
        """DS-03: malformed YAML is rejected (T09)."""
        self.reject('category: MR', 'category: [MR', 'YAML')

    def test_duplicate_yaml_key(self) -> None:
        """DS-03: duplicated nested keys cannot silently override values (T09)."""
        self.reject('  directory: MR', '  directory: MR\n  directory: OTHER', 'YAML')

    def test_nonstring_yaml_key(self) -> None:
        """DS-03: mapping keys must be strings (T09)."""
        self.reject('  directory: MR', '  12: MR', 'YAML')

    def test_unknown_nested_key(self) -> None:
        """DS-09: unknown constraints are never silently ignored (T10)."""
        self.reject('  directory: MR', '  directory: MR\n  silent: true', 'identity')

    def test_unknown_record(self) -> None:
        """DS-09: unsupported record kinds are rejected (T10)."""
        self.reject('record: documentType', 'record: other', 'record')

    def test_unknown_metadata_type(self) -> None:
        """DS-09: unsupported metadata types are rejected (T10)."""
        self.reject('type: documentReferenceList', 'type: integer', 'metadata.dependsOn.type')

    def test_invalid_regular_expression(self) -> None:
        """DS-03: a malformed regex cannot enter the snapshot (T10)."""
        self.reject('^MR-(?!000)[0-9]{3}$', '"["', 'identity.pattern')

    def test_invalid_sequence_capture(self) -> None:
        """DS-03: sequence extraction requires one capture group (T10)."""
        self.reject('^(DEC-[0-9]{3})-(?:FUN|SEC)$', '^DEC-[0-9]{3}$',
                    'identity.sequenceKeyPattern')

    def test_sequence_mismatch(self) -> None:
        """DS-09: an unmatched actual key fails instead of falling back silently."""
        text = self.source.replace('^(DEC-[0-9]{3})-(?:FUN|SEC)$', '^(OTHER)$')
        identity = self.load(text).categories['DEC'].identity
        with self.assertRaises(DocumentSchemaError) as caught:
            identity.sequence_key('DEC-003-SEC')
        self.assertEqual(caught.exception.field, 'identity.sequenceKeyPattern')
        self.assertEqual(caught.exception.origin, identity.origin)

    def test_unknown_parent_category(self) -> None:
        """DS-05: unresolved parent targets are rejected (T10)."""
        self.reject('    - MR\nsections:', '    - UNKNOWN\nsections:',
                    'hierarchy.parent.categories')

    def test_impossible_required_hierarchy(self) -> None:
        """DS-05: mandatory parent chains must have a possible root (T10)."""
        self.reject('    - MR\nsections:', '    - FR\nsections:',
                    'hierarchy.parent.categories')

    def test_conflicting_parent(self) -> None:
        """DS-04: forbidden parent cannot carry a required flag (T10)."""
        self.reject('    allowed: false\nsections:',
                    '    allowed: false\n    required: true\nsections:',
                    'hierarchy.parent')

    def test_overlapping_sections(self) -> None:
        """DS-03: required and optional sections must be disjoint (T10)."""
        self.reject('  - Stakeholders', '  - Intent', 'sections')

    def test_duplicate_sections(self) -> None:
        """DS-03: duplicate section names are rejected (T10)."""
        self.reject('  - Intent', '  - Intent\n  - Intent', 'sections.required')

    def test_conflicting_ontology(self) -> None:
        """DS-03: forbidden Turtle cannot also be required (T10)."""
        self.reject('ontology:\n  allowed: false',
                    'ontology:\n  allowed: false\n  required: true', 'ontology')

    def test_unknown_verification_section(self) -> None:
        """DS-05: Verification must reference a declared section (T10)."""
        self.reject('  section: Verification', '  section: Unknown', 'verification.section')

    def test_invalid_verification_count(self) -> None:
        """DS-03: a minimum is a nonnegative integer (T10)."""
        self.reject('  minItems: 1', '  minItems: -1', 'verification.minItems')

    def test_invalid_project_cardinality(self) -> None:
        """DS-03: fixed-file cardinality must be consistent (T10)."""
        self.reject('  min: 1', '  min: 2', 'cardinality')

    def test_invalid_path(self) -> None:
        """DS-09: directory declarations cannot escape the project (T10)."""
        self.reject('  directory: MR', '  directory: ../MR', 'identity.directory')

    def test_invalid_filename_template(self) -> None:
        """DS-09: unsupported filename templates are rejected (T10)."""
        self.reject("  filename: '{id}.md'", "  filename: '{id}.txt'", 'identity.filename')

    def test_version(self) -> None:
        """DS-09: unsupported contract versions are not interpreted (T11)."""
        self.reject('version: 3', 'version: 2', 'version')

    def test_boolean_not_integer(self) -> None:
        """DS-03: Python's bool/int relationship must not relax schema types."""
        self.reject('version: 3', 'version: true', 'version')

    def test_duplicate_category(self) -> None:
        """DS-03: the same category cannot be declared twice (T10)."""
        with self.assertRaisesRegex(DocumentSchemaError, 'Duplicate category'):
            self.load(self.source + fence(self.mr))

    def test_duplicate_common(self) -> None:
        """DS-03: multiple common records cannot override each other (T10)."""
        common = next(b for b in self.blocks if 'record: common\n' in b.content)
        with self.assertRaisesRegex(DocumentSchemaError, 'Duplicate common'):
            self.load(self.source + fence(common.content))

    def test_missing_common(self) -> None:
        """DS-03: no partial snapshot is returned for missing required records."""
        text = ''.join(fence(b.content) for b in self.blocks if 'record: common\n' not in b.content)
        with self.assertRaisesRegex(DocumentSchemaError, 'Missing common'):
            self.load(text)

    def test_unclosed_fence(self) -> None:
        """DS-03: incomplete normative editing is not treated as valid."""
        with self.assertRaisesRegex(DocumentSchemaError, 'closed, top-level'):
            self.load(self.source + f'\n```{INFO}\nrecord: common\n')

    def test_nested_fence(self) -> None:
        """DS-03: a normative-looking fence inside a container is rejected."""
        nested = '\n'.join('> ' + line for line in fence(self.mr).splitlines())
        with self.assertRaisesRegex(DocumentSchemaError, 'closed, top-level'):
            self.load(self.source + '\n' + nested)

    def test_immutable(self) -> None:
        """DS-07: neither snapshot nor nested metadata can be altered (T12)."""
        with self.assertRaises(FrozenInstanceError):
            self.snapshot.common.version = 4
        with self.assertRaises(TypeError):
            self.snapshot.categories['NEW'] = self.snapshot.categories['MR']
        with self.assertRaises(TypeError):
            self.snapshot.categories['MR'].metadata['parent'] = self.snapshot.common.metadata['parent']
        with self.assertRaises(FrozenInstanceError):
            self.snapshot.categories['DEC'].parent.required = False
        self.assertIsInstance(self.snapshot.categories['DEC'].parent.categories, tuple)

    def test_provenance(self) -> None:
        """DS-06: original blocks remain locatable, including inherited rules (T13)."""
        for name, item in self.snapshot.categories.items():
            self.assertEqual(item.origin.source_id, self.document.source_id)
            self.assertIn(f'category: {name}', self.document.extract(item.origin.span))
            self.assertIn('record: common', self.document.extract(item.common_origin.span))
        self.assertIn('record: projectDocument',
                      self.document.extract(self.snapshot.project_document.origin.span))

    def test_extension(self) -> None:
        """DS-08: a synthetic category uses the same acquisition path (T14)."""
        new = self.mr.replace('category: MR', 'category: XX').replace(
            '^MR-', '^XX-').replace('directory: MR', 'directory: XX')
        new = new.replace('    allowed: false',
                          '    allowed: true\n    required: true\n    categories:\n    - FR')
        schema = self.load(self.source + fence(new))
        item = schema.category_for_id('XX-007')
        self.assertEqual(item.category, 'XX')
        self.assertTrue(item.metadata['parent'].required)
        self.assertEqual(item.parent.categories, ('FR',))
        self.assertEqual(len(schema.categories), 5)

    def test_ambiguous_identifier(self) -> None:
        """DS-09: overlapping patterns cannot silently select a category."""
        new = self.mr.replace('category: MR', 'category: XX').replace(
            '^MR-', '^(?:MR|XX)-').replace('directory: MR', 'directory: XX')
        schema = self.load(self.source + fence(new))
        with self.assertRaisesRegex(DocumentSchemaError, 'Ambiguous identifier') as caught:
            schema.category_for_id('MR-002')
        self.assertEqual(caught.exception.origin, schema.categories['MR'].origin)
        self.assertEqual(caught.exception.related_origins,
                         (schema.categories['XX'].origin,))

    def test_duplicate_identity_pattern(self) -> None:
        """DS-09: identical category patterns are rejected at acquisition."""
        new = self.mr.replace('category: MR', 'category: XX').replace('directory: MR', 'directory: XX')
        with self.assertRaisesRegex(DocumentSchemaError, 'Duplicate category identity pattern'):
            self.load(self.source + fence(new))

    def test_directory_collision(self) -> None:
        """DS-09: Windows case-insensitive directory collisions are rejected."""
        new = self.mr.replace('category: MR', 'category: XX').replace('^MR-', '^XX-').replace('directory: MR', 'directory: mr')
        with self.assertRaisesRegex(DocumentSchemaError, 'Category directory collision'):
            self.load(self.source + fence(new))


    def test_line_endings(self) -> None:
        """DS-01, DS-06: LF and CRLF preserve semantics and source spans."""
        lf = self.source.replace('\r\n', '\n')
        for source in (lf, lf.replace('\n', '\r\n')):
            with self.subTest(crlf='\r\n' in source):
                schema = self.load(source)
                self.assertEqual(schema.document.source, source)
                item = schema.categories['DEC']
                self.assertEqual(item.metadata,
                                 self.snapshot.categories['DEC'].metadata)
                self.assertIn('category: DEC',
                              schema.document.extract(item.origin.span))

    def test_changed_rules_are_authoritative(self) -> None:
        """DS-08: common and category changes are interpreted as declared."""
        source = self.source.replace('- underReview', '- proposed')
        source = source.replace('- Stakeholders', '- Participants')
        schema = self.load(source)
        for item in schema.categories.values():
            self.assertEqual(item.metadata['status'].allowed_values,
                             ('approved', 'proposed'))
        self.assertIn('Participants', schema.categories['MR'].sections.optional)
        self.assertNotIn('Stakeholders', schema.categories['MR'].sections.optional)

    def test_optional_parent(self) -> None:
        """DS-04: effective parent requirement is derived from its contract."""
        source = self.source.replace('    required: true',
                                     '    required: false', 1)
        # The first such flag occurs in DEC hierarchy, not common metadata.
        schema = self.load(source)
        dec = schema.categories['DEC']
        self.assertTrue(dec.parent.allowed)
        self.assertFalse(dec.parent.required)
        self.assertFalse(dec.metadata['parent'].required)

    def test_recursive_category_with_root_alternative(self) -> None:
        """DS-05: category recursion is not itself a document hierarchy cycle."""
        new = self.mr.replace('category: MR', 'category: XX').replace(
            '^MR-', '^XX-').replace('directory: MR', 'directory: XX')
        new = new.replace('    allowed: false',
                          '    allowed: true\n    required: true\n'
                          '    categories:\n    - XX\n    - MR')
        schema = self.load(self.source + fence(new))
        self.assertEqual(schema.categories['XX'].parent.categories, ('XX', 'MR'))

    def test_empty_identity(self) -> None:
        """DS-03: a schema must not accept an empty identifier."""
        self.reject('^MR-(?!000)[0-9]{3}$', '"^$"', 'identity.pattern')

    def test_open_metadata_unsupported(self) -> None:
        """DS-09: an unsupported capability is rejected explicitly."""
        self.reject('additionalMetadata: false', 'additionalMetadata: true',
                    'additionalMetadata')

    def test_duplicate_project_document(self) -> None:
        """DS-03: the special project contract is singular in the supported language."""
        project = next(b for b in self.blocks
                       if 'record: projectDocument\n' in b.content)
        with self.assertRaisesRegex(DocumentSchemaError, 'Duplicate projectDocument'):
            self.load(self.source + fence(project.content))

    def test_reserved_windows_directory(self) -> None:
        """DS-09: invalid Windows path names are rejected at acquisition."""
        self.reject('  directory: MR', '  directory: CON', 'identity.directory')

if __name__ == '__main__':
    unittest.main()
