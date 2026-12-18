"""Finite declarative generation domains (DS-15–16)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest

from ddta_documentation import (
    DocumentSchemaError, DocumentSchemaSnapshot, generation_domain,
    load_schema_document, load_schema_file,
)
from ddta_markdown import parse_text

from test_schema import GUIDE, INFO, fence


class GenerationSchemaTests(unittest.TestCase):
    """Qualify domains from actual and deliberately changed normative rules."""

    @classmethod
    def setUpClass(cls) -> None:
        """Read the real guide and isolate the relevant declarations."""
        cls.schema = load_schema_file(GUIDE)
        cls.source = cls.schema.document.source.replace('\r\n', '\n')
        cls.mr = next(
            block.content
            for block in cls.schema.document.find_fenced_blocks(info=INFO)
            if 'category: MR\n' in block.content
        )
        cls.rule = (
            "  generation:\n"
            "    template: 'MR-{number}'\n"
            "    first: 1\n"
            "    last: 999\n"
            "    width: 3\n"
        )

    def changed(self, old: str, new: str) -> DocumentSchemaSnapshot:
        """Acquire a hypothetical change without touching normative files."""
        self.assertIn(old, self.source)
        return load_schema_document(parse_text(
            self.source.replace(old, new, 1),
            source_id='generation:test',
        ))

    def reject(self, old: str, new: str, field: str) -> None:
        """Require a structural normative error with source provenance."""
        with self.assertRaises(DocumentSchemaError) as caught:
            self.changed(old, new)
        self.assertEqual(caught.exception.field, field)
        self.assertEqual(caught.exception.origin.source_id, 'generation:test')

    def test_real_domains(self) -> None:
        """DS-16: all four approved categories qualify their entire domain."""
        for category in ('MR', 'FR', 'SR', 'DEC'):
            with self.subTest(category=category):
                groups = generation_domain(self.schema, category)
                self.assertEqual(len(groups), 999)
                self.assertEqual(groups[0].number, 1)
                self.assertEqual(groups[-1].number, 999)
                self.assertEqual(groups[-1].sequence_key, f'{category}-999')

    def test_dec_shared_key(self) -> None:
        """DS-16: DEC alternatives share a single ordinal and key."""
        group = generation_domain(self.schema, 'DEC')[3]
        self.assertEqual(group.sequence_key, 'DEC-004')
        self.assertEqual(
            tuple((a.variant, a.identifier) for a in group.identifiers),
            (('FUN', 'DEC-004-FUN'), ('SEC', 'DEC-004-SEC')),
        )

    def test_manual_only(self) -> None:
        """DS-15: generation is optional rather than an implied default."""
        schema = self.changed(self.rule, '')
        self.assertIsNone(schema.categories['MR'].identity.generation)
        self.assertEqual(generation_domain(schema, 'MR'), ())
        self.assertIs(schema.category_for_id('MR-001'),
                      schema.categories['MR'])

    def test_unknown_category(self) -> None:
        """DS-16: unknown categories are different from manual-only ones."""
        with self.assertRaises(KeyError):
            generation_domain(self.schema, 'Unknown')

    def test_modified_range(self) -> None:
        """DS-15–16: construction range does not constrain manual IDs."""
        schema = self.changed(self.rule, self.rule.replace(
            'first: 1', 'first: 8').replace('last: 999', 'last: 10'))
        groups = generation_domain(schema, 'MR')
        self.assertEqual(tuple(g.number for g in groups), (8, 9, 10))
        self.assertEqual(groups[0].identifiers[0].identifier, 'MR-008')
        self.assertIsNotNone(schema.category_for_id('MR-001'))

    def test_synthetic_category(self) -> None:
        """DS-15–16: new category and width need no Python rules."""
        extra = self.mr.replace('category: MR', 'category: XX')
        extra = extra.replace('^MR-(?!000)[0-9]{3}$', '^XX-[0-9]{2}$')
        extra = extra.replace('directory: MR', 'directory: XX')
        extra = extra.replace('MR-{number}', 'XX-{number}')
        extra = extra.replace('first: 1', 'first: 0')
        extra = extra.replace('last: 999', 'last: 2')
        extra = extra.replace('width: 3', 'width: 2')
        schema = load_schema_document(parse_text(
            self.source + '\n' + fence(extra), source_id='generation:test'))
        groups = generation_domain(schema, 'XX')
        self.assertEqual(tuple(g.sequence_key for g in groups),
                         ('XX-00', 'XX-01', 'XX-02'))

    def test_number_type(self) -> None:
        """DS-15: booleans and strings are not integers."""
        for replacement in ('true', "'1'", '1.0', '-1'):
            with self.subTest(replacement=replacement):
                self.reject(self.rule, self.rule.replace(
                    'first: 1', f'first: {replacement}'),
                    'identity.generation.first')

    def test_width(self) -> None:
        """DS-15: supported width is bounded."""
        for width in (0, 10):
            with self.subTest(width=width):
                self.reject(self.rule, self.rule.replace(
                    'width: 3', f'width: {width}'),
                    'identity.generation.width')

    def test_range(self) -> None:
        """DS-15: range must be ordered and fit the given width."""
        for replacement in ('last: 0', 'last: 1000'):
            with self.subTest(replacement=replacement):
                self.reject(
                    self.rule, self.rule.replace('last: 999', replacement),
                    'identity.generation')

    def test_domain_limit(self) -> None:
        """DS-15: excessive enumeration is rejected before use."""
        self.reject(self.rule, self.rule.replace('last: 999', 'last: 10001')
                    .replace('width: 3', 'width: 5'), 'identity.generation')

    def test_template_language(self) -> None:
        """DS-15: unsupported tokens, formatting and path components fail."""
        for template in ('MR', '{number}{number}', 'MR-{number:03}',
                         'MR-{number!r}', 'MR-{number.real}', '{other}',
                         'MR-{number}-{variant}', '../MR-{number}',
                         'MR-{{number}}', 'MR {number}', 'MR-{number}.'):
            with self.subTest(template=template):
                self.reject(
                    self.rule, self.rule.replace('MR-{number}', template),
                    'identity.generation.template')

    def test_variants(self) -> None:
        """DS-15: only distinct, portable and nonempty variants are allowed."""
        base = self.rule.replace('MR-{number}', 'MR-{number}-{variant}')
        for variants in ('[]', '[A, A]', '[A, true]', '[A, "x/y"]', 'A'):
            with self.subTest(variants=variants):
                self.reject(self.rule, base + f'    variants: {variants}\n',
                            'identity.generation.variants')

    def test_variants_without_token(self) -> None:
        """DS-15: an unused variant declaration is not silently ignored."""
        self.reject(self.rule, self.rule + '    variants: [A]\n',
                    'identity.generation.template')

    def test_unknown_key(self) -> None:
        """DS-15: unsupported capabilities fail explicitly."""
        self.reject(self.rule, self.rule + '    strategy: random\n',
                    'identity.generation')

    def test_missing_key(self) -> None:
        """DS-15: no implicit default for the number width."""
        self.reject(self.rule, self.rule.replace('    width: 3\n', ''),
                    'identity.generation')

    def test_bad_mapping(self) -> None:
        """DS-15: generation must have the declared mapping shape."""
        self.reject(self.rule, '  generation: true\n', 'identity.generation')

    def test_pattern_mismatch(self) -> None:
        """DS-16: domain must qualify against the existing identity pattern."""
        schema = self.changed(self.rule, self.rule.replace('MR-', 'ZZ-'))
        with self.assertRaises(DocumentSchemaError) as caught:
            generation_domain(schema, 'MR')
        self.assertEqual(caught.exception.field, 'identity.generation')
        self.assertEqual(caught.exception.origin.source_id, 'generation:test')

    def test_ambiguous_category(self) -> None:
        """DS-16: another matching category makes the domain unusable."""
        extra = self.mr.replace('category: MR', 'category: XX')
        extra = extra.replace('^MR-', '^(?:MR|XX)-')
        extra = extra.replace('directory: MR', 'directory: XX')
        schema = load_schema_document(parse_text(
            self.source + '\n' + fence(extra), source_id='generation:test'))
        with self.assertRaises(DocumentSchemaError) as caught:
            generation_domain(schema, 'MR')
        self.assertEqual(caught.exception.field, 'identity.pattern')
        self.assertTrue(caught.exception.related_origins)

    def test_unmapped_nature(self) -> None:
        """DS-16: an admitted identifier must have a usable local rule."""
        schema = self.changed('    FUN: functional\n', '')
        with self.assertRaises(DocumentSchemaError) as caught:
            generation_domain(schema, 'DEC')
        self.assertEqual(caught.exception.field, 'nature.values')

    def test_key_unavailable(self) -> None:
        """DS-16: sequence extraction cannot fall back to another key."""
        schema = self.changed('^(DEC-[0-9]{3})-(?:FUN|SEC)$', '^(OTHER)$')
        with self.assertRaises(DocumentSchemaError) as caught:
            generation_domain(schema, 'DEC')
        self.assertEqual(caught.exception.field, 'identity.sequenceKeyPattern')

    def test_distinct_variant_keys(self) -> None:
        """DS-16: individual variant keys cannot split the declared group."""
        schema = self.changed(
            '  sequenceKeyPattern: ^(DEC-[0-9]{3})-(?:FUN|SEC)$\n', '')
        with self.assertRaisesRegex(DocumentSchemaError,
                                    'Variants do not share'):
            generation_domain(schema, 'DEC')

    def test_repeated_key(self) -> None:
        """DS-16: distinct ordinals cannot alias the same key."""
        schema = self.changed('^(DEC-[0-9]{3})-(?:FUN|SEC)$',
                              '^(DEC)-[0-9]{3}-(?:FUN|SEC)$')
        with self.assertRaisesRegex(DocumentSchemaError,
                                    'Repeated sequence key'):
            generation_domain(schema, 'DEC')

    def test_case_collision(self) -> None:
        """DS-16: Windows-equivalent filenames are not independent."""
        rule = self.rule.replace('MR-{number}', 'MR-{number}-{variant}')
        rule += '    variants: [A, a]\n'
        source = self.source.replace(self.rule, rule).replace(
            '^MR-(?!000)[0-9]{3}$', '^MR-(?!000)[0-9]{3}-[Aa]$')
        schema = load_schema_document(parse_text(source))
        with self.assertRaisesRegex(DocumentSchemaError,
                                    'Conflicting generated ID'):
            generation_domain(schema, 'MR')

    def test_reserved_filename(self) -> None:
        """DS-16: generated filenames must be portable Windows components."""
        rule = self.rule.replace('MR-{number}', 'COM{number}')
        rule = rule.replace('last: 999', 'last: 1')
        rule = rule.replace('width: 3', 'width: 1')
        source = self.source.replace(self.rule, rule).replace(
            '^MR-(?!000)[0-9]{3}$', '^COM[0-9]$')
        schema = load_schema_document(parse_text(source))
        with self.assertRaisesRegex(DocumentSchemaError, 'portable path'):
            generation_domain(schema, 'MR')

    def test_conflict_with_project_document_name(self) -> None:
        """DS-16: a generated name must not identify the special document."""
        schema = self.changed('filename: PROJECT_FRAMING.md',
                              'filename: mr-001.md')
        with self.assertRaisesRegex(
            DocumentSchemaError, 'project document',
        ) as caught:
            generation_domain(schema, 'MR')
        self.assertEqual(caught.exception.related_origins,
                         (schema.project_document.origin,))

    def test_long_filename(self) -> None:
        """DS-16: generated paths respect the portable component limit."""
        schema = self.changed(self.rule, self.rule.replace('MR-', 'X' * 255))
        with self.assertRaisesRegex(DocumentSchemaError, 'exceeds 255'):
            generation_domain(schema, 'MR')

    def test_immutable_and_deterministic(self) -> None:
        """DS-15–16: declaration and results are immutable and stable."""
        rule = self.schema.categories['DEC'].identity.generation
        groups = generation_domain(self.schema, 'DEC')
        self.assertEqual(groups, generation_domain(self.schema, 'DEC'))
        with self.assertRaises(FrozenInstanceError):
            rule.first = 4
        with self.assertRaises(FrozenInstanceError):
            groups[0].number = 4
        with self.assertRaises(FrozenInstanceError):
            groups[0].identifiers[0].identifier = 'other'

    def test_line_endings(self) -> None:
        """DS-16: LF and CRLF do not change the qualified domain."""
        schema = load_schema_document(parse_text(
            self.source.replace('\n', '\r\n')))
        self.assertEqual(generation_domain(schema, 'DEC'),
                         generation_domain(self.schema, 'DEC'))
