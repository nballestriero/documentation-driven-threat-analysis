import unittest, copy, tempfile, subprocess, sys, json, hashlib
import yaml
from pathlib import Path
from ddta_ontology.diagnostic_policy import load_policy, classify, HERE
import test_reference_comparison as fixture_module

class PolicyTests(unittest.TestCase):
    def setUp(self):
        fixture=fixture_module.ComparisonTests(); fixture.setUp(); self.f=fixture
        self.f.p.remove((fixture_module.E.C, fixture_module.D.hasContractElement, fixture_module.E.Y))
    def test_default_and_alternative(self) -> None:
        """Verify RC-DIAG-01."""
        a=self.f.run_compare(); b=self.f.run_compare(policy=HERE/'diagnostic_review.yaml')
        self.assertEqual(a['diagnostics'][0]['severity'],'warning')
        self.assertEqual(b['diagnostics'][0]['severity'],'error')
        self.assertEqual(a['comparisons'],b['comparisons'])
        self.assertEqual(a['diagnostics'][0]['evidence'],b['diagnostics'][0]['evidence'])
    def test_missing_and_repair(self):
        p=copy.deepcopy(load_policy()); code='DDTA-RC-MISSING'; del p['severity'][code]
        a=self.f.run_compare(policy=p)['diagnostics'][0]
        self.assertEqual((a['severity'],a['classificationStatus']),('error','missing'))
        self.assertIn(code,a['configurationError']['message'])
        p['severity'][code]='information'; b=self.f.run_compare(policy=p)['diagnostics'][0]
        self.assertEqual(b['severity'],'information'); self.assertEqual(a['evidence'],b['evidence']); self.assertNotIn('configurationError',b)
    def test_invalid_level(self):
        p=copy.deepcopy(load_policy()); p['severity']['DDTA-RC-MISSING']='bad'
        with self.assertRaises(ValueError): load_policy(p)
    def test_unknown_code(self):
        p=copy.deepcopy(load_policy()); p['severity']['UNKNOWN']='warning'
        with self.assertRaises(ValueError): load_policy(p)
    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError): load_policy(Path(d)/'missing.yaml')
    def test_new_code_declarative(self):
        p=copy.deepcopy(load_policy()); code='NEW-CODE'; d={'code':code,'evidence':{'x':1}}
        self.assertEqual(classify(copy.deepcopy(d),p)['severity'],'error')
        p['severity'][code]='hint'; load_policy(p,catalog=set(p['severity']))
        self.assertEqual(classify(copy.deepcopy(d),p)['severity'],'hint')
    def test_duplicate_yaml(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'p.yaml'; p.write_text('id: a\nid: b\n')
            with self.assertRaises(ValueError): load_policy(p)
    def test_cli_yaml_repair_preserves_source_and_evidence(self) -> None:
        """Verify RC-API-04, RC-DIAG-01."""
        code='DDTA-RC-MISSING'
        source_files=sorted(HERE.rglob('*.py'))+sorted((HERE.parent.parent/'diagnostic-tool/ddta_diagnostics').rglob('*.py'))+[HERE.parent/'compare_reference_contracts.py']
        def hashes(): return [hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files]
        baseline=hashes()
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); project=d/'project.ttl'; knowledge=d/'knowledge.ttl'; policy=d/'policy.yaml'
            self.f.p.serialize(destination=project,format='turtle'); self.f.k.serialize(destination=knowledge,format='turtle')
            config=copy.deepcopy(load_policy()); del config['severity'][code]
            def run():
                policy.write_text(yaml.safe_dump(config),encoding='utf-8')
                return json.loads(subprocess.check_output([sys.executable,str(HERE.parent/'compare_reference_contracts.py'),'--project',str(project),'--knowledge',str(knowledge),'--function',str(fixture_module.E.F),'--policy',str(policy)],text=True))
            before=run(); self.assertEqual(before['diagnostics'][0]['severity'],'error'); self.assertIn(code,before['diagnostics'][0]['configurationError']['message'])
            config['severity'][code]='warning'; after=run()
            self.assertEqual(after['diagnostics'][0]['severity'],'warning')
            self.assertEqual(before['diagnostics'][0]['evidence'],after['diagnostics'][0]['evidence'])
            self.assertEqual(before['comparisons'],after['comparisons'])
            self.assertEqual(baseline,hashes())
    def test_catalog_policies_and_spec_agree(self):
        catalog=set(yaml.safe_load((HERE/'diagnostic_catalog.yaml').read_text(encoding='utf-8'))['codes'])
        default=load_policy(); review=load_policy(HERE/'diagnostic_review.yaml')
        self.assertEqual(catalog,set(default['severity'])); self.assertEqual(catalog,set(review['severity']))
        spec=(HERE.parent/'docs/REFERENCE_CONTRACT_COMPARISON.md').read_text(encoding='utf-8')
        table=spec.split('### Diagnostic catalog and default/experimental policy',1)[1].split('### Traceability',1)[0]
        rows={}
        for line in table.splitlines():
            if line.startswith('| '):
                fields=[v.strip() for v in line.strip('|').split('|')]
                if 'DDTA-RC-'+fields[0] in catalog: rows['DDTA-RC-'+fields[0]]=tuple(fields[2:4])
        self.assertEqual(rows,{code:(default['severity'][code],review['severity'][code]) for code in catalog})
