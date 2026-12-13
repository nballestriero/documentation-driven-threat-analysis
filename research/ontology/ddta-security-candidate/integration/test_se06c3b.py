"""SEC-R5 / INT-API-05: require explicit, consistent removal provenance."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import yaml

import test_se03 as baseline
from ddta_security.interpreter import analyze
from ddta_security.semantics import load_semantics, validate_payload


class RemovalContractTests(unittest.TestCase):
    """Check catalog acquisition and the current public payload boundary."""

    @classmethod
    def setUpClass(cls) -> None:
        """Use the real interpreter and a fixture with two protection kinds."""
        baseline.InterpreterTests.setUpClass()
        cls.addClassCleanup(baseline.InterpreterTests.doClassCleanups)
        fixture = baseline.InterpreterTests()
        cls.payload = analyze(
            fixture.model('04_BOTH'), fixture.knowledge, fixture.snapshot,
        ).payload
        if len(cls.payload['effectRemovals']) != 1:
            raise AssertionError('Expected exactly one concrete removal')

    def edit_rule(self, section: str) -> Path:
        """Copy the catalog and remove only the mandatory origin declaration.

        Args:
            section: Either produce or resolve.outputs.

        Returns:
            Temporary manifest path with an intentionally invalid rule.
        """
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        catalog = Path(directory.name) / 'evaluation'
        shutil.copytree(
            baseline.ROOT / 'ontologies/security/evaluation', catalog,
        )
        path = catalog / 'rules/SEC-R5.yaml'
        rule = yaml.safe_load(path.read_text(encoding='utf-8'))
        fields = (rule['produce'] if section == 'produce'
                  else rule['resolve']['outputs'])
        del fields['originEvidence']
        path.write_text(yaml.safe_dump(rule), encoding='utf-8')
        return catalog / 'manifest.yaml'

    def test_rule_requires_origin(self) -> None:
        """Reject a rule template without an origin field during acquisition."""
        with self.assertRaisesRegex(ValueError, 'originEvidence'):
            load_semantics(self.edit_rule('produce'))

    def test_resolver_requires_origin(self) -> None:
        """Reject omission from the declared inverse-removal output contract."""
        with self.assertRaisesRegex(ValueError, 'invalid resolver inputs or outputs'):
            load_semantics(self.edit_rule('resolve.outputs'))

    def test_payload_requires_origin(self) -> None:
        """Reject a removal without its explicit source; never infer one."""
        payload = deepcopy(self.payload)
        del payload['effectRemovals'][0]['originEvidence']
        with self.assertRaisesRegex(ValueError, 'originEvidence'):
            validate_payload(payload)

    def test_payload_origin_type(self) -> None:
        """Reject empty and non-string evidence identifiers."""
        for value in ('', None, 42):
            with self.subTest(value=value):
                payload = deepcopy(self.payload)
                payload['effectRemovals'][0]['originEvidence'] = value
                with self.assertRaises(ValueError):
                    validate_payload(payload)

    def test_payload_origin_consistency(self) -> None:
        """Reject unrelated references even when every JSON field is valid."""
        context = next(row for row in self.payload['securityEvidence']
                       if row['kind'] == 'contextProtection')
        for key, value in (
            ('originEvidence', 'missing-id'),
            ('originEvidence', context['id']),
            ('inputTarget', 'urn:test:other-input'),
            ('effect', 'urn:test:other-effect'),
            ('goal', 'urn:test:other-goal'),
            ('origin', {'entity': 'urn:test:other-function'}),
        ):
            with self.subTest(key=key, value=value):
                payload = deepcopy(self.payload)
                payload['effectRemovals'][0][key] = value
                with self.assertRaisesRegex(ValueError, 'inconsistent removal origin'):
                    validate_payload(payload)

    def test_real_producer(self) -> None:
        """The genuine result retains the direct origin and validates intact."""
        before = deepcopy(self.payload)
        removal = self.payload['effectRemovals'][0]
        direct = next(row for row in self.payload['securityEvidence']
                      if row['kind'] == 'representationProtection')
        self.assertEqual(removal['originEvidence'], direct['id'])
        validate_payload(self.payload)
        self.assertEqual(self.payload, before)

    def test_published_example(self) -> None:
        """The documented composite example already meets the current contract."""
        path = (baseline.ROOT / 'integration/overlay/ontologies/security/'
                'examples/coverage/ENCRYPTED_COMPOSITE_RESULT.json')
        result = json.loads(path.read_text(encoding='utf-8'))
        payload = result['payload']
        self.assertTrue(payload['effectRemovals'])
        validate_payload(payload)


if __name__ == '__main__':
    unittest.main(verbosity=2)
