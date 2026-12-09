"""Reproduce the transmission case. Domain-specific experiment, not engine code."""
import argparse, json, subprocess, sys, os
import jsonschema
from pathlib import Path
from rdflib import Graph, RDF, OWL, URIRef
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'tools/pattern-tool'))
import pattern_engine as engine

def run(args):
    p=subprocess.run([sys.executable,*map(str,args)],cwd=ROOT,capture_output=True,encoding="utf-8",env={**os.environ,"PYTHONUTF8":"1"})
    if p.returncode: raise RuntimeError(p.stdout+'\n'+p.stderr)
    return p.stdout

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--out-dir',type=Path,required=True); p.add_argument('--skip-render',action='store_true'); a=p.parse_args()
    out=a.out_dir.resolve()
    # refuse writing generated files anywhere within source tree
    if out==ROOT or ROOT in out.parents: raise SystemExit('Choose output directory outside tesiStabile')
    out.mkdir(parents=True,exist_ok=True)
    knowledge=out/'knowledge'
    run(['tools/ontology-tool/ontology_from_md.py','--source','ontologies/core/DDTA_CORE.md','--source','ontologies/cryptography/DDTA_CRYPTOGRAPHY.md','--source','ontologies/cryptography/DDTA_CRYPTOGRAPHY_CONTRACTS.md','--generate','--output-dir',knowledge])
    kfiles=[knowledge/'core.ttl',knowledge/'cryptography.ttl']; k=engine.read_graph(kfiles)
    catalog=['ontologies/patterns','ontologies/cryptography']; registry=engine.discover([ROOT/x for x in catalog]); ids=['PAT-COMM-01','PAT-CRYPTO-TRANSMISSION-01']; modules=['core','cryptography']
    schema=json.loads((ROOT/"tools/pattern-tool/result.schema.json").read_text(encoding="utf-8"))
    expected={ '01_GENERIC':(1,0,1,0), '02_PLAINTEXT':(1,0,1,0), '03_ENCRYPTED':(1,1,1,1), '04_INFERRED':(1,0,1,1), '05_BROKEN':(0,0,0,0), '06_MIXED':(1,1,1,1) }
    rows=[]
    for path in sorted(HERE.glob('[0-9][0-9]_*.ttl')):
        counts=[]
        for profile in ['none','rdfs-chain']:
            parent=None
            for key in ids:
                dest=out/'runs'/path.stem/profile/key
                text=run(['tools/pattern-tool/pattern_engine.py','--catalog',*catalog,'--pattern',key,'--project',path,'--knowledge',*kfiles,'--module','core','--module','cryptography','--experimental','--inference',profile,'--out-dir',dest]); report=json.loads(text)
                jsonschema.validate(report,schema)
                counts.append(report['matchCount'])
                if parent is None: parent=report
                else:
                    parents=[m['bindings'] for m in parent['matches']]
                    assert all(any(all(m['bindings'].get(role)==value for role,value in b.items()) for b in parents) for m in report['matches']), 'Specialization is not subset'
        assert tuple(counts)==expected[path.stem],(path.stem,counts)
        rows.append(dict(case=path.stem,coreAsserted=counts[0],cryptoAsserted=counts[1],coreInferred=counts[2],cryptoInferred=counts[3]))
    graph_reports=[]
    if not a.skip_render:
        def render(name,g):
            target=out/'graphs'/name; target.mkdir(parents=True,exist_ok=True)
            ttl=target/'input.ttl'; ttl.write_text(engine.nt(g),encoding='utf-8',newline='\n')
            # Add only type declarations of referenced specialist individuals from generated knowledge.
            # These are rendering context, not project facts or pattern conditions.
            projection=Graph()
            for s,p,o in g:
                if isinstance(o,URIRef) and p!=RDF.type:
                    for cls in k.objects(o,RDF.type):
                        if (cls,RDF.type,OWL.Class) in k: projection.add((o,RDF.type,cls))
            types=target/'vocabulary_projection.ttl'; types.write_text(''.join(f'@prefix {prefix}: <{namespace}> .\n' for prefix,namespace in sorted(k.namespaces()) if any(str(term).startswith(str(namespace)) for t in projection for term in t))+engine.nt(projection),encoding='utf-8',newline='\n')
            result=run(['tools/visualization-tool/scripts/pipeline.py','--guides-md','ontologies/core/DDTA_CORE_VISUALIZATION.md','--ttl',ttl,types,'--view','functional-flow','--out-dir',target]); print(result.strip())
            d=json.loads((target/'06_diagnostics.json').read_text(encoding='utf-8'))
            graph_reports.append(dict(graph=name,warnings=[x['code'] for x in d['diagnostici'] if x['severity']=='warning'],information=[x['code'] for x in d['diagnostici'] if x['severity']=='info']))
        for key in ids: render(key,engine.resolve(registry,key,True)['graph'])
        for path in sorted(HERE.glob('[0-9][0-9]_*.ttl')): render(path.stem,engine.read_graph([path]))
    summary={'cases':rows,'executions':len(rows)*4,'graphs':graph_reports,'status':'PASS'}
    (out/'summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n',encoding='utf-8',newline='\n'); print(json.dumps(summary,indent=2))
if __name__=='__main__': main()
