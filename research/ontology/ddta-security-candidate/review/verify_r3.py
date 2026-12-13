"""Run the approved specialist declaration and plate scenario review checks."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rdflib import Graph, Literal, Namespace, RDF

from verify import ROOT, BASE, D, S, C, CS, E, K, load
from specialist import validate_knowledge
from security_review import analyze

START = (E.CameraImageStore, 'stored', E.StoredPlateImage)
END = (E.RecognizePlateNumber, 'output', E.PlateNumber)
CASES = ROOT / 'examples/plate-gate'


def knowledge_graph(directory: Path, extensions: list[Path] | None = None,
                    include_cryptography: bool = True) -> Graph:
    """Use original generator for base modules and approved-candidate sheets."""
    tools = BASE / 'tools'
    sys.path[:0] = [str(tools / name) for name in
                    ('pattern-tool', 'ontology-tool', 'diagnostic-tool')]
    directory.mkdir(parents=True, exist_ok=True)
    sources = []
    for path in sorted((BASE / 'ontologies').rglob('*.md')):
        if not include_cryptography and 'cryptography' in path.parts:
            continue
        if '```yaml ddta-ontology\n' in path.read_text(encoding='utf-8'):
            if path.name == 'DDTA_DATA.md':
                path = ROOT / 'ontologies/data/DDTA_DATA.md'
            sources += ['--source', str(path)]
    for name in ('core/DDTA_CORE_RESOURCE_TYPE.md', 'security/DDTA_SECURITY.md'):
        path = directory / Path(name).name
        text = (ROOT / 'ontologies' / name).read_text(encoding='utf-8')
        path.write_text(text.replace('yaml ddta-ontology-candidate', 'yaml ddta-ontology')
                        .replace('status: proposed', 'status: approved'), encoding='utf-8')
        sources += ['--source', str(path)]
    output = directory / 'generated'
    cmd = [sys.executable, str(tools / 'ontology-tool/ontology_from_md.py'),
           *sources, '--generate', '--output-dir', str(output)]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    if extensions is None:
        extensions = [ROOT / 'examples/CONTEXT_TYPES.ttl']
        if include_cryptography:
            extensions.append(ROOT / 'ontologies/cryptography/CRYPTOGRAPHY_SECURITY.ttl')
    return load(*sorted(output.glob('*.ttl')), *extensions)


def copy_graph(graph: Graph) -> Graph:
    """Return an independent copy of a graph for a negative test."""
    result = Graph()
    result += graph
    return result


def local_transit(result: dict) -> dict:
    """Select the unique transit observation in this review example."""
    return next(row for row in result['rows'] if row['direction'] == 'transit')


def run_tests(knowledge: Graph) -> dict:
    """Run positive cases, negative checks and a declarative extension test."""
    checks = {}
    report = {}
    checks['specialist_knowledge_valid'] = not validate_knowledge(knowledge)
    cases = [('01_PLAIN', 0, 0), ('02_ENCRYPTED', 1, 0),
             ('03_TUNNEL', 0, 1), ('04_BOTH', 1, 1)]
    for name, representation, context in cases:
        project = load(CASES / f'{name}.ttl')
        result = analyze(project, knowledge, START, END)
        report[name] = result
        checks[name + '_unique_path'] = not result['issues'] and len(result['rows']) == (14 if representation else 10)
        if result['issues']:
            continue
        transit = local_transit(result)
        checks[name + '_transit'] = (len(transit['effects']), len(transit['context_goals'])) == (representation, context)
        checks[name + '_goal'] = (len(transit['requirements']) == 1 and
                                  transit['requirements'][0]['recognized'] == bool(representation or context))
        checks[name + '_context_local'] = not any(row['context_goals'] for row in result['rows'] if row['direction'] != 'transit')
        checks[name + '_no_project_effects'] = not any(list(project.subjects(p, None)) for p in (S.appliesEffect, S.removesEffect, S.protectsGoal))
        if representation:
            checks[name + '_resolved_removal'] = any(row['operation'] == str(E.DecryptPlateImage) and row['direction'] == 'output' and len(row['removed']) == 1 and not row['effects'] for row in result['rows'])
        if context and not representation:
            checks[name + '_outside_tunnel_uncovered'] = any(not r['recognized'] for row in result['rows'] if row['direction'] != 'transit' for r in row['requirements'])
    # SEC-EXT-02 through 07: reject deliberately malformed declared knowledge.
    mutations = [
        ('missing_goal', (CS.EncryptionEffect, S.hasGoal, None), None, 'SEC-EXT-02'),
        ('two_goals', None, (CS.EncryptionEffect, S.hasGoal, S.Integrity), 'SEC-EXT-02'),
        ('unknown_goal', (CS.EncryptionEffect, S.hasGoal, None), (CS.EncryptionEffect, S.hasGoal, E.UnknownGoal), 'SEC-EXT-02'),
        ('input_as_target', (CS.EncryptionEffect, S.referenceTarget, None), (CS.EncryptionEffect, S.referenceTarget, C.EncryptionReferenceSource), 'SEC-EXT-03'),
        ('unknown_effect', None, (C.Decryption, S.removesEffect, E.UnknownEffect), 'SEC-EXT-04'),
        ('missing_inverse', (C.Decryption, D.isInverseFunctionOf, C.Encryption), None, 'SEC-EXT-05'),
        ('wrong_resource_type', None, (C.Encryption, S.protectsGoal, S.Confidentiality), 'SEC-EXT-06'),
        ('unknown_context_goal', None, (K.EncryptedChannel, S.protectsGoal, E.UnknownGoal), 'SEC-EXT-06'),
        ('orphan_effect', (C.Encryption, S.appliesEffect, CS.EncryptionEffect), None, 'SEC-EXT-04'),
        ('typo_security_predicate', None, (C.Encryption, S.applyEffect, CS.EncryptionEffect), 'SEC-EXT-01'),
        ('ambiguous_reference_occurrence', None, (C.EncryptionReferenceResult, D.hasSubContractElement, C.EncryptionReferenceResult), 'SEC-EXT-03'),
    ]
    report['negative_knowledge'] = {}
    for name, remove, add, code in mutations:
        bad = copy_graph(knowledge)
        if remove is not None:
            bad.remove(remove)
        if add is not None:
            bad.add(add)
        issues = validate_knowledge(bad)
        report['negative_knowledge'][name] = issues
        checks['reject_' + name] = any(issue['code'] == code for issue in issues)
    encrypted = load(CASES / '02_ENCRYPTED.ttl')
    # Distinguish requirement on resource from requirement on payload.
    resource_goal = copy_graph(encrypted)
    resource_goal.add((E.CameraToProcessingChannel, S.requiresGoal, S.Confidentiality))
    row = local_transit(analyze(resource_goal, knowledge, START, END))
    checks['resource_goal_not_satisfied_by_payload'] = {r['target']: r['recognized'] for r in row['requirements']} == {str(E.PlateTransitPayload): True, str(E.CameraToProcessingChannel): False}
    # Goal remains if a protected channel is downgraded; other layer survives.
    for name, expected in [('03_TUNNEL', False), ('04_BOTH', True)]:
        changed = load(CASES / f'{name}.ttl')
        changed.set((E.CameraToProcessingChannel, D.hasResourceType, K.PlainChannel))
        row = local_transit(analyze(changed, knowledge, START, END))
        checks[name + '_downgrade_goal_retained'] = len(row['requirements']) == 1 and row['requirements'][0]['recognized'] == expected and not row['context_goals']
        report[name + '_downgrade'] = row
    bad_project = copy_graph(encrypted)
    bad_project.add((E.EncryptPlateImage, S.appliesEffect, CS.EncryptionEffect))
    checks['reject_manual_project_effect'] = any(i['code'] == 'SEC-EXT-07' for i in analyze(bad_project, knowledge, START, END)['issues'])
    scoped_project = copy_graph(encrypted)
    scoped_project += load(ROOT / 'examples/contract-scope/CONTRACT_GOAL.ttl')
    result = analyze(scoped_project, knowledge, START, END)
    checks['accept_goal_on_contract'] = not result['issues']
    row = local_transit(result)
    observation = next(c for c in row['contract_observations']
                       if c['contract'] == str(E.PlateTransitContract))
    checks['element_effect_not_promoted_to_contract'] = (
        not observation['effects'] and observation['requirements'][0]['status'] == 'coverage-not-recognized'
        and row['requirements'][0]['recognized'])
    report['contract_goal_with_element_effect'] = result
    bad_project = copy_graph(encrypted)
    bad_project.add((E.PlateTransitPayload, S.requiresGoal, E.UnknownGoal))
    checks['reject_undeclared_project_goal'] = any(i['code'] == 'SEC-EXT-07' for i in analyze(bad_project, knowledge, START, END)['issues'])
    whole = copy_graph(knowledge)
    whole.set((CS.EncryptionEffect, S.referenceTarget, C.EncryptionReferenceOutput))
    aggregate_project = copy_graph(encrypted)
    aggregate_project += load(ROOT / 'examples/contract-scope/CONTRACT_GOAL.ttl')
    result = analyze(aggregate_project, whole, START, END)
    row = local_transit(result)
    observation = next(c for c in row['contract_observations']
                       if c['contract'] == str(E.PlateTransitContract))
    checks['whole_single_root_output'] = (not validate_knowledge(whole) and
        len(observation['effects']) == 1 and observation['requirements'][0]['recognized'])
    checks['contract_effect_not_distributed_to_element'] = (
        not row['effects'] and not row['requirements'][0]['recognized'])
    checks['aggregate_not_inferred_on_distinct_contract'] = all(
        not obs['effects'] for r in result['rows'] if r['operation'] == str(E.DecryptPlateImage)
        for obs in r['contract_observations'])
    report['whole_contract_effect'] = result
    extra = copy_graph(aggregate_project)
    extra.add((E.PlateTransitContract, D.hasContractElement, E.ExtraPart))
    extra.add((E.ExtraPart, RDF.type, D.ContractElement))
    extra.add((E.ExtraPart, D.hasContentType, C.Plaintext))
    result = analyze(extra, whole, START, END)
    checks['aggregate_extra_root_not_covered'] = not any(
        obs['effects'] for r in result['rows'] for obs in r['contract_observations'])
    from pattern_engine import materialize
    contract_only = copy_graph(aggregate_project)
    contract_only.remove((E.PlateTransitPayload, S.requiresGoal, None))
    view = materialize(contract_only, whole)
    checks['no_implicit_goal_assertions'] = not list(view.objects(E.PlateTransitPayload, S.requiresGoal))
    element_only = copy_graph(encrypted)
    view = materialize(element_only, knowledge)
    checks['no_implicit_contract_goal'] = not list(view.objects(E.PlateTransitContract, S.requiresGoal))
    report['aggregate_extra_root'] = result
    for name, expected in [('01_PLAIN', False), ('03_TUNNEL', True)]:
        scoped = load(CASES / f'{name}.ttl')
        scoped.add((E.PlateTransitContract, S.requiresGoal, S.Confidentiality))
        result = analyze(scoped, knowledge, START, END)
        obs = next(c for c in local_transit(result)['contract_observations']
                   if c['contract'] == str(E.PlateTransitContract))
        checks[name + '_contract_context'] = obs['requirements'][0]['recognized'] == expected
    # The effect is inherited through existing CORE FunctionType chains.
    specialized = copy_graph(encrypted)
    specialized.set((E.EncryptPlateImage, D.hasFunctionType, C.SymmetricEncryption))
    specialized.set((E.PlateKey, D.hasContentType, C.SymmetricKey))
    checks['specialized_function_inherits_effect'] = len(local_transit(analyze(specialized, knowledge, START, END))['effects']) == 1
    wrong_output = copy_graph(encrypted)
    wrong_output.set((E.PlateTransitPayload, D.hasContentType, C.Plaintext))
    wrong = analyze(wrong_output, knowledge, START, END)
    checks['incompatible_output_no_invented_effect'] = not local_transit(wrong)['effects'] and any(d['code'] == 'DDTA-RC-NO-SEMANTIC-OVERLAP' for c in wrong['comparisons'] for d in c['diagnostics'])
    report['incompatible_output'] = wrong
    no_goals = copy_graph(encrypted)
    no_goals.remove((None, S.requiresGoal, None))
    row = local_transit(analyze(no_goals, knowledge, START, END))
    checks['descriptive_analysis_without_goals'] = len(row['effects']) == 1 and not row['requirements']
    # A new specialist uses exactly the same vocabulary and API. All its
    # declarations are in TTL, with no crypto names in the analysis adapter.
    alt = Namespace('urn:ddta:review:other:')
    with tempfile.TemporaryDirectory() as directory:
        extended = knowledge_graph(Path(directory), extensions=[
            ROOT / 'examples/CONTEXT_TYPES.ttl',
            ROOT / 'examples/extension/OTHER_KNOWLEDGE.ttl'],
            include_cryptography=False)
    checks['other_specialist_without_crypto'] = not any(
        str(term).startswith(str(C)) or str(term).startswith(str(CS))
        for triple in extended for term in triple)
    checks['new_specialist_valid'] = not validate_knowledge(extended)
    other = load(ROOT / 'examples/extension/OTHER_PROJECT.ttl')
    result = analyze(other, extended, START, END)
    report['other_specialist'] = result
    row = local_transit(result)
    checks['new_goal_effect_inferred'] = len(row['effects']) == 1 and row['effects'][0]['goals'] == [str(alt.Goal)] and row['requirements'][0]['recognized']
    checks['new_goal_effect_removed'] = any(r['removed'] and not r['effects'] for r in result['rows'])
    # A synthetic two-root contract exercises local aggregate matching without
    # pretending that the single-element path establishes aggregate transit.
    composite_knowledge = copy_graph(extended)
    composite_knowledge.set((alt.Effect, S.referenceTarget, alt.Output))
    composite_knowledge.add((alt.Output, D.hasContractElement, alt.Meta))
    composite_knowledge.add((alt.Meta, RDF.type, D.ContractElement))
    composite_knowledge.add((alt.Meta, D.hasContentType, alt.AuxiliaryType))
    for predicate in (D.minOccurs, D.maxOccurs):
        composite_knowledge.add((alt.Meta, predicate, Literal(1)))
    composite_project = copy_graph(other)
    composite_project.add((E.PlateTransitContract, D.hasContractElement, E.Meta))
    composite_project.add((E.Meta, RDF.type, D.ContractElement))
    composite_project.add((E.Meta, D.hasContentType, alt.AuxiliaryType))
    for predicate in (D.minOccurs, D.maxOccurs):
        composite_project.add((E.Meta, predicate, Literal(1)))
    composite_project.add((E.PlateTransitContract, S.requiresGoal, alt.Goal))
    result = analyze(composite_project, composite_knowledge, START, END)
    local = next(r for r in result['rows'] if r['operation'] == str(E.TransformPlateImage)
                 and r['direction'] == 'output')
    obs = next(c for c in local['contract_observations']
               if c['contract'] == str(E.PlateTransitContract))
    checks['composite_whole_output_local_binding'] = (len(obs['effects']) == 1 and
        obs['requirements'][0]['recognized'] is True and not local['effects'])
    obs = next(c for c in local_transit(result)['contract_observations']
               if c['contract'] == str(E.PlateTransitContract))
    checks['composite_partial_path_unresolved'] = (not obs['effects'] and
        obs['requirements'][0]['recognized'] is None)
    report['composite_whole_output'] = result
    # Reuse the historical external query; select only candidates matching a
    # missing goal at the channel occurrence. No inference of applicability.
    external = load(ROOT / 'external/OdTMIntegratedModel.ttl',
                    ROOT / 'external/d3fend.ttl', ROOT / 'mapping/ALIGNMENTS.ttl',
                    ROOT / 'previous-mappings/ATTACK_SUPPLEMENT.ttl')
    query = (ROOT / 'mapping/EXTERNAL_CHAIN.rq').read_text(encoding='utf-8')
    rows = [list(map(str, row)) for row in external.query(query)]
    report['candidate_lookup'] = {}
    for name, representation, context in cases:
        missing = {req['goal'] for req in local_transit(report[name])['requirements']
                   if not req['recognized']}
        report['candidate_lookup'][name] = [row for row in rows
                                             if row[0] in missing and row[1] == str(D.CommunicationChannel)]
    checks['gap_external_candidates'] = {row[-1].split('#')[-1] for row in report['candidate_lookup']['01_PLAIN']} == {'MessageEncryption', 'EncryptedTunnels'}
    checks['no_gap_lookup_when_covered'] = all(not report['candidate_lookup'][name] for name, _, _ in cases[1:])
    report['checks'] = checks
    report['passed'] = sum(checks.values())
    report['total'] = len(checks)
    return report


def main() -> int:
    """Run the review or inspect a particular project and extension overlay."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=['01_PLAIN', '02_ENCRYPTED', '03_TUNNEL', '04_BOTH'])
    parser.add_argument('--validate-extension', type=Path, action='append')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        knowledge = knowledge_graph(Path(directory))
        if args.validate_extension:
            for path in args.validate_extension:
                knowledge += load(path)
            issues = validate_knowledge(knowledge)
            print(json.dumps(issues, ensure_ascii=False, indent=2))
            return int(bool(issues))
        if args.case:
            result = analyze(load(CASES / f'{args.case}.ttl'), knowledge, START, END)
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return int(bool(result['issues']))
        report = run_tests(knowledge)
    (ROOT / 'verification/R3_RESULTS.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for name, passed in report['checks'].items():
        print(f'{"PASS" if passed else "FAIL"}: {name}')
    print(f"{report['passed']}/{report['total']} checks passed")
    return int(report['passed'] != report['total'])


if __name__ == '__main__':
    raise SystemExit(main())
