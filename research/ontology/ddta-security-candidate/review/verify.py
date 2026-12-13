"""Verify revised SECURITY and the bounded DATA-04/05/06 review examples.

Uses the original ontology generator, materializer and contract comparator.
Path projection is a review utility, not a normative execution or security engine.
"""
from __future__ import annotations

from collections import defaultdict
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from rdflib import Graph, Namespace, RDF, OWL

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'baseline/tesiStabile'
D = Namespace('https://w3id.org/ddta/core#')
P = Namespace('https://w3id.org/ddta/process#')
T = Namespace('https://w3id.org/ddta/data#')
S = Namespace('https://w3id.org/ddta/security#')
C = Namespace('https://w3id.org/ddta/cryptography#')
CS = Namespace('https://w3id.org/ddta/cryptography/security#')
E = Namespace('https://example.org/ddta/plate-gate#')
X = Namespace('https://example.org/ddta/transmission#')
K = Namespace('urn:ddta:security:example:')


def load(*paths: Path) -> Graph:
    """Load named Turtle sources without modifying them."""
    graph = Graph()
    for path in paths:
        graph.parse(path, format='turtle')
    return graph


def elements(graph: Graph, operation, predicate) -> set:
    """Return root contract elements for an operation and direction."""
    return {element for contract in graph.objects(operation, predicate)
            for element in graph.objects(contract, D.hasContractElement)}


def access_issues(graph: Graph) -> list:
    """Check DATA-04/05 and the simple DATA-06 access binding profile."""
    issues = []
    for kind, relation, contract in [(T.ReadStep, T.readsFrom, P.declaresOutputContract),
                                     (T.WriteStep, T.writesTo, P.declaresInputContract)]:
        for step in graph.subjects(RDF.type, kind):
            contents = set(graph.objects(step, relation))
            contracts = set(graph.objects(step, contract))
            roots = elements(graph, step, contract)
            if len(contents) != 1:
                issues.append((str(step), 'access-content-count'))
            if len(contracts) != 1 or len(roots) != 1:
                issues.append((str(step), 'access-contract-unresolved'))
    return sorted(issues)


def project_path(graph: Graph) -> dict:
    """Project explicit local handoffs and transformations as occurrence edges.

    Node keys retain operation, direction and element, not just data identity.
    Only the review's unique one-content, single-channel, explicit-order profile
    is supported. A single-step realization can expose the step output/input.
    No general branching, temporal execution, or preservation inference.
    """
    edges = defaultdict(set)
    ops = set(graph.subjects(D.hasInputContract)) | set(graph.subjects(D.hasOutputContract))
    steps = set(graph.subjects(P.declaresInputContract)) | set(graph.subjects(P.declaresOutputContract))
    ins = {op: elements(graph, op, D.hasInputContract) for op in ops}
    outs = {op: elements(graph, op, D.hasOutputContract) for op in ops}
    ins.update({op: elements(graph, op, P.declaresInputContract) for op in steps})
    outs.update({op: elements(graph, op, P.declaresOutputContract) for op in steps})

    def edge(a, b):
        edges[a].add(b)

    for op in ops | steps:
        for source in ins.get(op, set()):
            for result in outs.get(op, set()):
                if source == result or (result, D.isDerivedFrom, source) in graph:
                    edge((op, 'input', source), (op, 'output', result))
    # Local, ordered operations with a common element. Require unique origin.
    candidates = defaultdict(set)
    for relation, group, owner in [(D.mustPrecede, ops, [D.hasPrimaryFunction, D.hasSupportFunction]),
                                   (D.hasNextStep, steps, [D.hasStep])]:
        for a,b in graph.subject_objects(relation):
            if a not in group or b not in group:
                continue
            owners_a = {x for p in owner for x in graph.subjects(p, a)}
            owners_b = {x for p in owner for x in graph.subjects(p, b)}
            if not owners_a & owners_b:
                continue
            for element in outs[a] & ins[b]:
                candidates[(b, 'input', element)].add((a, 'output', element))
    for target, sources in candidates.items():
        if len(sources) == 1:
            edge(next(iter(sources)), target)
    for channel in graph.subjects(RDF.type, D.CommunicationChannel):
        senders = set(graph.subjects(D.usesChannelForOutput, channel))
        receivers = set(graph.subjects(D.usesChannelForInput, channel))
        if len(senders) != 1 or len(receivers) != 1:
            continue
        sender, receiver = next(iter(senders)), next(iter(receivers))
        if (len(set(graph.objects(sender, D.usesChannelForOutput))) != 1 or
                len(set(graph.objects(receiver, D.usesChannelForInput))) != 1):
            continue
        if len(set(graph.objects(channel, D.hasSource))) != 1 or len(set(graph.objects(channel, D.hasDestination))) != 1:
            continue
        for element in outs.get(sender, set()) & ins.get(receiver, set()):
            edge((sender, 'output', element), (channel, 'transit', element))
            edge((channel, 'transit', element), (receiver, 'input', element))
    # Read / write: only resolve a single content and single root of one contract.
    invalid = {step for step, _ in access_issues(graph)}
    for step, relation, direction in [(s,T.readsFrom,'output') for s in graph.subjects(RDF.type,T.ReadStep)] + [(s,T.writesTo,'input') for s in graph.subjects(RDF.type,T.WriteStep)]:
        if str(step) in invalid:
            continue
        content = next(graph.objects(step, relation))
        roots = outs.get(step,set()) if direction == 'output' else ins.get(step,set())
        element = next(iter(roots))
        for store in graph.subjects(D.stores, content):
            stored = (store, 'stored', content)
            port = (step, direction, element)
            edge(stored, port) if direction == 'output' else edge(port, stored)
    # A single-step process can expose the same documented root in its function.
    for process, function in graph.subject_objects(D.realizesFunction):
        members = set(graph.objects(process,D.hasStep))
        if len(members) != 1:
            continue
        step = next(iter(members))
        for element in outs.get(step,set()) & outs.get(function,set()):
            edge((step,'output',element),(function,'output',element))
        for element in ins.get(step,set()) & ins.get(function,set()):
            edge((function,'input',element),(step,'input',element))
    return edges


def path_between(edges: dict, start: tuple, end: tuple) -> list:
    """Return a unique simple documented path, or no resolved path."""
    paths = []
    todo = [[start]]
    while todo:
        path = todo.pop()
        if path[-1] == end:
            paths.append(path)
            if len(paths) > 1:
                return []
            continue
        todo.extend(path+[node] for node in edges.get(path[-1],()) if node not in path)
    return paths[0] if paths else []


def verify() -> dict:
    """Execute focused checks and save actual evidence separately."""
    tools = BASE/'tools'
    sys.path[:0] = [str(tools/name) for name in ('pattern-tool','ontology-tool','diagnostic-tool')]
    from pattern_engine import materialize
    from ddta_ontology.reference_comparison import compare
    checks = {}
    report = {}
    ont = BASE/'ontologies'
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        candidates = []
        for name in ('core/DDTA_CORE_RESOURCE_TYPE.md','security/DDTA_SECURITY.md'):
            path = tmp/Path(name).name
            text = (ROOT/'ontologies'/name).read_text(encoding='utf-8')
            path.write_text(text.replace('yaml ddta-ontology-candidate','yaml ddta-ontology').replace('status: proposed','status: approved'),encoding='utf-8')
            candidates += ['--source', str(path)]
        def generate(name, sources):
            dest = tmp/name
            cmd = [sys.executable,str(tools/'ontology-tool/ontology_from_md.py'),*sources,'--generate','--output-dir',str(dest)]
            result = subprocess.run(cmd,capture_output=True,text=True)
            if result.returncode:
                raise RuntimeError(result.stdout+result.stderr)
            report[name+'_generation'] = result.stdout
            return dest
        old = generate('original',['--source-dir',str(ont)])
        sources = []
        for path in sorted(ont.rglob('*.md')):
            if not any(line.strip() == "```yaml ddta-ontology" for line in path.read_text(encoding="utf-8").splitlines()):
                continue
            if path.name == 'DDTA_DATA.md':
                path = ROOT/'ontologies/data/DDTA_DATA.md'
            sources += ['--source',str(path)]
        new = generate('revised',sources+candidates)
        for name in ('data','process','cryptography'):
            checks[name+'_ttl_unchanged'] = (old/f'{name}.ttl').read_bytes() == (new/f'{name}.ttl').read_bytes()
        base_core, new_core = load(old/'core.ttl'), load(new/'core.ttl')
        # Bnodes generated for property chains can have different IDs. Check
        # containment after canonicalization via graph_diff.
        from rdflib.compare import graph_diff, to_isomorphic
        _, removed, added = graph_diff(to_isomorphic(base_core),to_isomorphic(new_core))
        checks['core_additive_resource_type'] = not len(removed) and len(added)>0
        sec = load(new/'security.ttl')
        checks['two_security_classes'] = set(sec.subjects(RDF.type,OWL.Class)) - {n for n in sec.subjects(OWL.unionOf,None)} == {S.SecurityGoal,S.SecurityEffect}
        checks['obsolete_requirement_absent'] = not any(str(n)==str(S.SecurityRequirement) for t in sec for n in t)
        checks['no_copy_vocabulary'] = not any('Copy' in str(n) or 'DataBehavior' in str(n) for t in sec for n in t)
        knowledge = load(*sorted(new.glob('*.ttl')),ROOT/'ontologies/cryptography/CRYPTOGRAPHY_SECURITY.ttl',ROOT/'examples/CONTEXT_TYPES.ttl')
        for name in ('01_GENERIC','03_ENCRYPTED','04_INFERRED'):
            project = load(BASE/'examples/patterns/transmission'/f'{name}.ttl')
            view = materialize(project,knowledge)
            expect = name != '01_GENERIC'
            checks[name+'_effect'] = ((X.PrepareMessage,S.appliesEffect,CS.EncryptionEffect) in view) == expect
            checks[name+'_removal'] = ((X.RecoverMessage,S.removesEffect,CS.EncryptionEffect) in view) == expect
            if expect:
                native = compare(project,knowledge,X.PrepareMessage,mode='explicit',reference=C.EncryptionReferenceOutput)
                paths = [m['concretePath'] for comp in native['comparisons'] for m in comp['matches'] if m['referencePath']==[str(C.EncryptionReferenceResult)]]
                checks[name+'_target'] = paths == [[str(X.TransmittedData)]]
                report[name+'_comparison'] = native
        context = load(ROOT/'examples/CONTEXT_EXAMPLES.ttl')
        inferred = materialize(context,knowledge)
        checks['context_goal_inherited'] = (K.Channel,S.protectsGoal,S.Confidentiality) in inferred
        checks['context_not_on_endpoints_or_content'] = all(not list(inferred.objects(x,S.protectsGoal)) for x in (K.Source,K.Destination,K.Content,K.Store))
        # Recompute after replacing only the resource type. Keep required goal.
        context.remove((K.Channel,D.hasResourceType,K.EncryptedChannel))
        context.add((K.Channel,D.hasResourceType,K.PlainChannel))
        changed = materialize(context,knowledge)
        checks['goal_remains_after_change'] = (K.Channel,S.requiresGoal,S.Confidentiality) in changed
        checks['context_coverage_no_longer_recognized'] = (K.Channel,S.protectsGoal,S.Confidentiality) not in changed
        report['local_goal_comparison'] = {
            'before': 'ideal contribution recognized' if (K.Channel,S.protectsGoal,S.Confidentiality) in inferred else 'no contribution recognized',
            'after': 'ideal contribution recognized' if (K.Channel,S.protectsGoal,S.Confidentiality) in changed else 'no contribution recognized',
            'goal': str(S.Confidentiality), 'scope': str(K.Channel)}
        # DATA configuration from baseline, then additive patch.
        config = load(BASE/'examples/plate-gate/PASSO16_DATA.ttl')
        checks['original_access_contract_gap'] = len(access_issues(config))==2
        config += load(ROOT/'examples/configuration/CONFIGURATION_CONTRACTS.ttl')
        checks['configuration_access_resolved'] = not access_issues(config)
        start = (E.OCRConfigurationStableStore,'stored',E.OCRRetrainingConfigurationFile)
        end = (E.OCRRunningStore,'stored',E.OCRRetrainingConfigurationRuntime)
        config_path = path_between(project_path(config),start,end)
        checks['configuration_path'] = len(config_path)==4
        report['configuration_path'] = config_path
        multiple = Graph(); multiple += config
        multiple.add((E.WriteOCRConfigurationStep,T.writesTo,E.OtherContent))
        checks['multiple_write_contents_rejected'] = bool(access_issues(multiple)) and not path_between(project_path(multiple),start,end)
        config.remove((E.WriteOCRConfigurationStep,P.declaresInputContract,None))
        checks['order_alone_no_path'] = not path_between(project_path(config),start,end)
        plate = load(ROOT/'examples/plate-gate/PLATE_READ_ANALYZE.ttl')
        checks['plate_access_resolved'] = not access_issues(plate)
        start = (E.CameraImageStore,'stored',E.StoredPlateImage)
        end = (E.RecognizePlateNumber,'output',E.PlateNumber)
        path = path_between(project_path(plate),start,end)
        checks['plate_path_complete'] = len(path)==10
        checks['plate_path_crosses_channel'] = (E.CameraToProcessingChannel,'transit',E.PlateImage) in path
        report['plate_path'] = path
        missing = Graph(); missing += plate
        missing.remove((E.PlateNumber,D.isDerivedFrom,E.PlateImage))
        checks['missing_derivation_no_path'] = not path_between(project_path(missing),start,end)
        missing = Graph(); missing += plate
        missing.remove((E.ReceivePlateImage,D.usesChannelForInput,E.CameraToProcessingChannel))
        checks['missing_receive_channel_no_path'] = not path_between(project_path(missing),start,end)
        ambiguous = Graph(); ambiguous += plate
        ambiguous.add((E.SendPlateImage,D.usesChannelForOutput,E.OtherChannel))
        checks['multiple_send_channels_no_guess'] = not path_between(project_path(ambiguous),start,end)
        ambiguous = Graph(); ambiguous += plate
        ambiguous.add((E.ReadPlateImageStep,T.readsFrom,E.OtherContent))
        checks['multiple_read_contents_rejected'] = bool(access_issues(ambiguous)) and not path_between(project_path(ambiguous),start,end)
        # Check historical external query on preserved sources; no live update.
        external = load(ROOT/'external/OdTMIntegratedModel.ttl',ROOT/'external/d3fend.ttl',ROOT/'mapping/ALIGNMENTS.ttl',ROOT/'previous-mappings/ATTACK_SUPPLEMENT.ttl')
        rows = [list(map(str,row)) for row in external.query((ROOT/'mapping/EXTERNAL_CHAIN.rq').read_text(encoding='utf-8'))]
        checks['external_candidates_retained'] = len(rows)==2 and {r[-1].split('#')[-1] for r in rows}=={'MessageEncryption','EncryptedTunnels'}
        report['external_chain'] = rows
        for name in ('core','security'):
            (ROOT/'verification'/f'{name}.ttl').write_bytes((new/f'{name}.ttl').read_bytes())
    report['checks'] = checks
    report['passed'] = sum(checks.values()); report['total'] = len(checks)
    return report


if __name__ == '__main__':
    result = verify()
    (ROOT/'verification/RESULTS.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    for name,passed in result['checks'].items():
        print(f'{"PASS" if passed else "FAIL"}: {name}')
    print(f"{result['passed']}/{result['total']} checks passed")
    raise SystemExit(0 if all(result['checks'].values()) else 1)
