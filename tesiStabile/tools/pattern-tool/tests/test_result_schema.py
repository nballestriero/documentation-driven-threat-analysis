"""Verify the single current native result contract (PAT-INT-03, INT-API-05)."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[3]


class ResultSchemaTests(unittest.TestCase):
    """The native payload is not a second version of EngineResult."""

    def test_examples_and_obsolete_format(self) -> None:
        """Validate all current examples; reject obsolete versions and coordinates."""
        schema = json.loads((ROOT / 'tools/pattern-tool/result.schema.json').read_text(
            encoding='utf-8'))
        validator = Draft202012Validator(schema)
        reports = list((ROOT / 'examples/patterns/transmission/generated').rglob('result.json'))
        self.assertEqual(len(reports), 25)
        for path in reports:
            with self.subTest(path=path):
                validator.validate(json.loads(path.read_text(encoding='utf-8')))
        report = next(json.loads(path.read_text(encoding='utf-8')) for path in reports
                      if json.loads(path.read_text(encoding='utf-8'))['matchCount'])
        obsolete = deepcopy(report)
        obsolete['schemaVersion'] = '0.1'
        self.assertFalse(validator.is_valid(obsolete))
        obsolete = deepcopy(report)
        obsolete['matches'][0]['evidence'][0]['locations'] = []
        self.assertFalse(validator.is_valid(obsolete))
