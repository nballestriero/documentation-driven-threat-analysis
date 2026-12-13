"""Reproduce SEC-POL acceptance cases with unchanged R3 and pattern services."""
import argparse
import copy
import json
from pathlib import Path
import tempfile

import yaml
from rdflib import Graph, URIRef
from verify import ROOT, BASE, D, S, E, K, load
from verify_r3 import knowledge_graph, CASES
from policy_review import load_policies, evaluate

P = ROOT / 'examples/policies'
ROLE = 'urn:ddta:role:transit:'


def main():
    """Execute focused positive and negative checks and preserve results."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=['01_PLAIN', '02_ENCRYPTED', '03_TUNNEL', '04_BOTH'])
    parser.add_argument('--add-communication', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        knowledge = knowledge_graph(Path(directory))
        from pattern_engine import discover, resolve
        registry = discover([P / 'DDTA_POLICY_PATTERNS.md',
                             BASE / 'ontologies/patterns/DDTA_COMMUNICATION_PATTERNS.md'])
        patterns = {key: resolve(registry, key, experimental=True) for key in registry}
        rules = load_policies(P / 'POLICIES.yaml', patterns, knowledge)

        def project(name, boundaries=True):
            graph = load(CASES / f'{name}.ttl')
            graph.remove((None, S.requiresGoal, None))
            if boundaries:
                graph += load(P / 'BOUNDARIES.ttl')
            return graph

        def run(graph, selected=rules):
            return evaluate(graph, knowledge, patterns, selected)

        if args.case:
            graph = project(args.case)
            if args.add_communication:
                graph += load(P / 'NEW_COMMUNICATION.ttl')
            print(json.dumps(run(graph), indent=2, ensure_ascii=False))
            return 0
        checks, report = {}, {}
        for name, expected in [('01_PLAIN', False), ('02_ENCRYPTED', True),
                               ('03_TUNNEL', True), ('04_BOTH', True)]:
            graph = project(name)
            before = set(graph)
            result = run(graph)
            report[name] = result
            checks[name+'_two_rules'] = all(len(p['matches']) == 1 for p in result['policies'])
            checks[name+'_coverage'] = all(p['matches'][0]['status'] == ('recognized' if expected else 'coverage-not-recognized') for p in result['policies'])
            checks[name+'_no_assertion'] = set(graph) == before and not list(graph.triples((None,S.requiresGoal,None)))
        graph = project('04_BOTH')
        graph += load(P / 'NEW_COMMUNICATION.ttl')
        result = run(graph)
        report['new_communication'] = result
        for policy in result['policies']:
            states = {m['bindings'][ROLE+'Channel']: m['status'] for m in policy['matches']}
            checks[policy['id']+'_new_exchange'] = states == {str(E.CameraToProcessingChannel): 'recognized', str(E.StatusChannel): 'coverage-not-recognized'}
        graph.set((E.StatusChannel, D.hasResourceType, K.EncryptedChannel))
        checks['new_exchange_repaired'] = all(m['status']=='recognized' for p in run(graph)['policies'] for m in p['matches'])
        result = run(project('01_PLAIN', boundaries=False))
        checks['no_boundary_is_not_pass'] = result['policies'][1]['status']=='no-match'
        graph = project('01_PLAIN')
        graph.remove((E.ReceivePlateImage, D.usesChannelForInput, None))
        checks['no_exchange_is_not_pass'] = all(p['status']=='no-match' for p in run(graph)['policies'])
        graph = project('01_PLAIN')
        graph.add((E.SendPlateImage, D.usesChannelForOutput, E.OtherChannel))
        checks['ambiguous_channel_unresolved'] = all(m['status']=='unresolved' for p in run(graph)['policies'] for m in p['matches'])
        one = copy.deepcopy(rules[0]); one['where'] = {ROLE+'Sender': str(E.SendPlateImage), ROLE+'Receiver': str(E.ReceivePlateImage)}
        graph = project('04_BOTH'); graph += load(P/'NEW_COMMUNICATION.ttl')
        checks['select_exact_ports'] = len(run(graph,[one])['policies'][0]['matches']) == 1
        path_rule = copy.deepcopy(rules[0]); path_rule['scope']['kind']='path'; del path_rule['scope']['channel']
        result = run(project('03_TUNNEL'),[path_rule])
        report['path_scope'] = result
        checks['tunnel_not_endpoint_protection'] = result['policies'][0]['matches'][0]['status']=='coverage-not-recognized'
        checks['path_includes_ports'] = len(result['policies'][0]['matches'][0]['points'])==3
        # A longer path uses the original pattern, not a bespoke matcher.
        original = load_policies(P / 'LONG_PATH.yaml', patterns, knowledge)
        result = run(project('02_ENCRYPTED'), original)
        report['long_path'] = result
        matches = result['policies'][0]['matches']
        checks['original_pattern_long_path'] = (len(matches) == 1 and
            matches[0]['status'] == 'recognized' and len(matches[0]['points']) == 7)
        checks['original_pattern_no_match_not_pass'] = run(project('01_PLAIN'), original)['policies'][0]['status'] == 'no-match'
        all_boundaries = copy.deepcopy(rules[1]); all_boundaries['where'] = {}
        graph = project('04_BOTH'); graph += load(P / 'NEW_COMMUNICATION.ttl')
        checks['all_documented_boundary_pairs'] = len(run(graph,[all_boundaries])['policies'][0]['matches']) == 2
        for name, mutate in [('unknown_goal', lambda r:r.update(goal='urn:unknown')),('unknown_pattern',lambda r:r.update(pattern='UNKNOWN')),('unknown_role',lambda r:r['where'].update({'urn:unknown':'urn:value'})),('unknown_scope',lambda r:r['scope'].update(kind='unknown'))]:
            bad=copy.deepcopy(rules); mutate(bad[0]); path=Path(directory)/'invalid.yaml'; path.write_text(yaml.safe_dump(bad),encoding='utf-8')
            try:
                load_policies(path,patterns,knowledge)
            except ValueError:
                checks['reject_'+name]=True
            else:
                checks['reject_'+name]=False
        report.update(checks=checks,passed=sum(checks.values()),total=len(checks))
        (ROOT/'verification/R4_RESULTS.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        for name, passed in checks.items():
            print(f'{"PASS" if passed else "FAIL"}: {name}')
        print(f'{report["passed"]}/{report["total"]} checks passed')
        return int(not all(checks.values()))


if __name__ == '__main__':
    raise SystemExit(main())
