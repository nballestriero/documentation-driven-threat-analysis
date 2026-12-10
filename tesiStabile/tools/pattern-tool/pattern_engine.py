"""Generic positive RDF pattern compiler. No DDTA domain-specific rules."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import re
import sys
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from threading import RLock
from typing import Any

import yaml
from markdown_it import MarkdownIt
from rdflib import Graph, Literal, OWL, RDF, RDFS, URIRef
from rdflib.collection import Collection
from rdflib.compare import to_canonical_graph
from rdflib.plugins.sparql.evaluate import CUSTOM_EVALS
from rdflib.plugins.sparql.parserutils import CompValue
from rdflib.plugins.sparql.sparql import AlreadyBound, FrozenBindings, QueryContext
from rdflib.query import ResultRow
from rdflib.term import Identifier
from yaml.nodes import MappingNode

_QUERY_LOCK = RLock()
Triple = tuple[Identifier, Identifier, Identifier]
PatternRegistry = dict[str, tuple[dict[str, Any], Path]]

class ConfigError(ValueError):
    """An invalid pattern card, graph, or recognition configuration."""

    pass

def require(ok: object, message: str) -> None:
    """Reject a condition that violates the pattern authoring or execution profile."""
    if not ok:
        raise ConfigError(message)

def digest(value: object) -> str:
    """Fingerprint a JSON-compatible value with a deterministic key order."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def iri(s: object) -> bool:
    """Recognize an absolute IRI spelling accepted by the card profile."""
    return isinstance(s,str) and bool(re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:[^\s<>]+$',s))
def strings(x: object) -> bool:
    """Check that a value is a list of nonempty strings."""
    return isinstance(x,list) and all(isinstance(v,str) and v for v in x)
class UniqueLoader(yaml.SafeLoader):
    """Load card YAML with strict unique string keys."""

    pass
def unique_mapping(loader: UniqueLoader, node: MappingNode) -> dict[str, Any]:
    """Construct a YAML mapping, rejecting non-string or duplicate keys."""
    out={}
    for key,value in node.value:
        k=loader.construct_object(key)
        require(isinstance(k,str) and k not in out, "Duplicate or invalid YAML key")
        out[k]=loader.construct_object(value)
    return out
UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)

def triples(g: Graph) -> list[Triple]:
    """Order RDF triples by their N3 term spelling for deterministic output."""
    return sorted(g,key=lambda t:tuple(v.n3() for v in t))
def nt(g: Graph) -> str:
    """Serialize sorted triples without changing the graph."""
    return ''.join(' '.join(v.n3() for v in t)+' .\n' for t in triples(g))
def read_graph(paths: Iterable[str | Path]) -> Graph:
    """Parse the explicitly supplied Turtle inputs into a new graph."""
    g=Graph()
    for p in paths:
        g.parse(str(p),format='turtle')
    return g

def discover(
    paths: Iterable[str | Path], *,
    on_definition: Callable[[Path], None] | None = None,
) -> PatternRegistry:
    """Load selected cards and register their definition dependencies.

    Args:
        paths: Explicit Markdown files or directories for standalone discovery.
        on_definition: Optional callback receiving each resolved definition path,
            including a missing path before its existence is checked.

    Returns:
        Card metadata and Turtle paths indexed by unique pattern ID.

    Raises:
        ConfigError: Invalid card, duplicate identity or absent definition.

    References:
        PAT-INT-01.
    """
    registry={}; identities=set()
    files=sorted({f.resolve() for p in map(Path,paths) for f in (p.rglob('*.md') if p.is_dir() else [p])})
    for f in files:
        for token in MarkdownIt().parse(f.read_text(encoding='utf-8-sig')):
            if token.type!='fence' or token.info.strip()!='yaml ddta-pattern':
                continue
            try:
                d=yaml.load(token.content,Loader=UniqueLoader)
            except yaml.YAMLError as e:
                raise ConfigError(f"{f}: invalid YAML: {e}") from e
            required={'record','id','iri','module','category','status','requires','definition','inference'}
            require(isinstance(d,dict) and required<=d.keys() and d.keys()<=required|{'extends','variables','distinct'},f'{f}: invalid fields')
            require(d['record']=='pattern' and all(isinstance(d[k],str) and d[k] for k in ['id','module','category']) and re.fullmatch(r'[A-Za-z0-9_-]+',d['id']) and iri(d['iri']),f'{f}: invalid identity')
            require(d['id'] not in registry and d['iri'] not in identities,f'{f}: duplicate identity')
            require(d['status'] in ['proposed','approved'] and d['inference'] in ['none','rdfs-chain'],f'{f}: invalid status/profile')
            require(strings(d['requires']) and d['module'] in d['requires'],f'{f}: requires must include module')
            df=d['definition']; require(isinstance(df,dict) and set(df)=={'format','file'} and df['format']=='turtle' and isinstance(df['file'],str) and not Path(df['file']).is_absolute(),f'{f}: invalid definition')
            path=(f.parent/df['file']).resolve()
            if on_definition is not None:
                on_definition(path)
            require(path.is_file(),f'{f}: missing TTL {path}')
            if 'extends' in d:
                require(isinstance(d['extends'],str),f'{f}: extends must be one id')
            if 'variables' in d:
                require(isinstance(d['variables'],dict) and set(d['variables'])=={'namespace'} and iri(d['variables']['namespace']),f'{f}: invalid variable namespace')
            distinct=d.get('distinct',[]); require(isinstance(distinct,list) and all(strings(x) and len(x)>=2 and len(set(x))==len(x) for x in distinct),f'{f}: invalid distinct')
            registry[d['id']]=(d,path); identities.add(d['iri'])
    require(registry,'No pattern declarations found')
    return registry

def resolve(
    registry: PatternRegistry, key: str, experimental: bool = False,
    stack: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Resolve inherited graphs and role constraints.

    Args:
        registry: Discovered card metadata and definition paths.
        key: Pattern ID to resolve.
        experimental: Permit proposed definitions and proposed ancestors.
        stack: Ancestor IDs on the current recursive resolution path.

    Returns:
        Resolved graph, namespaces, distinct constraints, modules, ancestors,
        ordered roles and card metadata.

    Raises:
        ConfigError: Unknown ID, cycle, invalid graph or role declaration.

    References:
        PAT-INT-02.
    """
    require(key in registry,f'Unknown pattern {key}'); require(key not in stack,f'Cycle: {stack+(key,)}')
    d,path=registry[key]; require(experimental or d['status']=='approved',f'{key}: use --experimental')
    g=Graph(); namespaces=set(); distinct=[]; modules=set(d['requires']); ancestors=[]
    if 'extends' in d:
        parent=resolve(registry,d['extends'],experimental,stack+(key,)); g+=parent['graph']; namespaces.update(parent['namespaces']); distinct+=parent['distinct']; modules.update(parent['modules']); ancestors=parent['ancestors']+[d['extends']]
    if 'variables' in d:
        namespaces.add(d['variables']['namespace'])
    require(namespaces,f'{key}: no variable namespace'); require(not any(a!=b and a.startswith(b) for a in namespaces for b in namespaces),f'{key}: overlapping namespaces')
    try:
        g+=read_graph([path])
    except Exception as e:
        raise ConfigError(f"{key}: invalid pattern TTL: {e}") from e
    distinct+=d.get('distinct',[])
    def variable(x: Identifier) -> bool:
        """Identify role IRIs by the resolved variable namespaces."""
        return isinstance(x,URIRef) and any(str(x).startswith(n) for n in namespaces)
    roles=set()
    for s,p,o in g:
        require(isinstance(s,URIRef) and isinstance(p,URIRef) and isinstance(o,(URIRef,Literal)),f'{key}: blank nodes unsupported')
        require(not variable(p) and not (p==RDF.type and variable(o)),f'{key}: variable predicates/classes unsupported')
        roles.update(x for x in (s,o) if variable(x))
    require(roles and len(g),f'{key}: empty pattern')
    require(all(URIRef(x) in roles for group in distinct for x in group),f'{key}: unknown distinct role')
    return dict(graph=g,namespaces=namespaces,distinct=distinct,modules=modules,ancestors=ancestors,roles=sorted(roles),metadata=d)

def compile_query(p: dict[str, Any]) -> tuple[str, dict[URIRef, str]]:
    """Compile the positive graph and distinct-role constraints into an ordered SPARQL SELECT."""
    names={r:f'v{i:03}' for i,r in enumerate(p['roles'])}
    def term(x: Identifier) -> str:
        """Map a role to its query variable; preserve fixed RDF terms."""
        return '?'+names[x] if x in names else x.n3()
    lines=['  '+' '.join(term(x) for x in t)+' .' for t in triples(p['graph'])]
    pairs={tuple(sorted((URIRef(a),URIRef(b)))) for group in p['distinct'] for a,b in itertools.combinations(group,2)}
    lines+=['  FILTER (!sameTerm('+term(a)+', '+term(b)+'))' for a,b in sorted(pairs)]
    # generic roles denote named individuals, not literals or blank nodes
    lines+=['  FILTER (isIRI(?'+v+'))' for v in names.values()]
    variables=' '.join('?'+v for v in names.values())
    return 'SELECT DISTINCT '+variables+'\nWHERE {\n'+'\n'.join(lines)+'\n}\nORDER BY '+variables+'\n',names

def materialize(project: Graph, knowledge: Graph) -> Graph:
    """Explicit limited profile: subclass, subproperty, transitivity and property chains.
    No domain/range, sameAs, existential rules, consistency checking or full OWL RL.
    Axioms from knowledge only; facts from project + fixed knowledge relationships.
    """
    g=Graph(); g+=project; context=Graph(); context+=knowledge; context+=project
    subclasses=list(knowledge.subject_objects(RDFS.subClassOf)); subprops=list(knowledge.subject_objects(RDFS.subPropertyOf)); transitive=list(knowledge.subjects(RDF.type,OWL.TransitiveProperty))
    chains=[]
    for p,node in knowledge.subject_objects(OWL.propertyChainAxiom):
        chain=list(Collection(knowledge,node)); require(chain and all(isinstance(x,URIRef) for x in chain),'Unsupported property chain'); chains.append((p,chain))
    # only facts with a project-derived first edge are emitted; knowledge may support subsequent edges
    while True:
        additions=set()
        for a,b in subclasses:
            if isinstance(a,URIRef) and isinstance(b,URIRef):
                additions.update((s,RDF.type,b) for s in g.subjects(RDF.type,a))
        for a,b in subprops:
            if isinstance(a,URIRef) and isinstance(b,URIRef):
                additions.update((s,b,o) for s,o in g.subject_objects(a))
        for p,chain in chains+[(p,[p,p]) for p in transitive]:
            for s,o in g.subject_objects(chain[0]):
                ends={o}
                for predicate in chain[1:]:
                    ends={v for x in ends for v in context.objects(x,predicate)}
                additions.update((s,p,x) for x in ends)
        additions-=set(g)
        if not additions:
            return g
        for t in additions: g.add(t); context.add(t)

def rdf_term(x: Identifier) -> dict[str, str]:
    """Encode a named RDF node or literal in the native Patterns result format."""
    if isinstance(x,URIRef):
        return {'termType':'NamedNode','value':str(x)}
    if isinstance(x,Literal):
        d={'termType':'Literal','value':str(x)}
        if x.datatype:
            d['datatype']=str(x.datatype)
        if x.language:
            d['language']=x.language
        return d
    raise ConfigError('Unsupported result term')

def selective_query(graph: Graph, query: str) -> list[ResultRow]:
    """Use RDFLib SPARQL, with a generic adaptive BGP join for connected patterns.
    RDFLib's default static order can enumerate huge Cartesian products of types.
    Only the BGP join order changes; FILTER, SELECT, DISTINCT and ORDER BY remain RDFLib.
    """
    def join(ctx: QueryContext, patterns: list[Triple]) -> Iterator[FrozenBindings]:
        """Evaluate a basic graph pattern using an adaptive join order."""
        if not patterns:
            yield ctx.solution(); return
        def rank(t: Triple) -> tuple[int, tuple[str, ...]]:
            """Rank candidate patterns by indexed cardinality, then lexical order."""
            bound=tuple(ctx[x] for x in t)
            # Count candidate triples using graph indexes, not a domain-specific heuristic.
            return (sum(1 for _ in ctx.graph.triples(bound)), tuple(str(x) for x in t))
        t=min(patterns,key=rank); remaining=list(patterns); remaining.remove(t)
        bound=tuple(ctx[x] for x in t)
        for actual in ctx.graph.triples(bound):
            c=ctx.push()
            try:
                for x,b,v in zip(t,bound,actual):
                    if b is None:
                        c[x]=v
            except AlreadyBound:
                continue
            yield from join(c,remaining)
    def evaluator(ctx: QueryContext, part: CompValue) -> Iterator[FrozenBindings]:
        """Intercept only the BGP evaluation of the graph owned by this invocation."""
        if part.name!='BGP' or ctx.graph is not graph:
            raise NotImplementedError
        return join(ctx,part.triples)
    with _QUERY_LOCK:
        key='ddta_pattern_selective_bgp'
        require(key not in CUSTOM_EVALS,'BGP evaluator already registered')
        CUSTOM_EVALS[key]=evaluator
        try:
            return list(graph.query(query))
        finally: del CUSTOM_EVALS[key]

def validate_vocabulary(p: dict[str, Any], knowledge: Graph, modules: Iterable[str]) -> None:
    """Validate the resolved pattern against the selected OWL vocabulary.

    Shared by normative acquisition and the standalone recognizer.
    """
    require(p['modules']<=set(modules),'Missing modules: '+str(sorted(p['modules']-set(modules))))
    for s,pr,o in p['graph']:
        require(pr==RDF.type or (pr,RDF.type,OWL.ObjectProperty) in knowledge or (pr,RDF.type,OWL.DatatypeProperty) in knowledge, f'Unknown predicate: {pr}')
        if pr==RDF.type:
            require((o,RDF.type,OWL.Class) in knowledge, f'Unknown class: {o}')
        for term in (s,o):
            if isinstance(term,URIRef) and term not in p['roles'] and pr!=RDF.type:
                require(any(knowledge.triples((term,None,None))), f'Unknown fixed individual: {term}')

def run_pattern(
    p: dict[str, Any], project: Graph, knowledge: Graph,
    modules: Iterable[str], profile: str | None = None,
) -> dict[str, Any]:
    """Recognize a resolved pattern without changing the model or vocabulary.

    Args:
        p: Resolved pattern structure, including graph, roles and metadata.
        project: Asserted project RDF graph.
        knowledge: Explicitly selected normative OWL graph.
        modules: Active module identifiers.
        profile: Optional override of the card's declared inference profile.

    Returns:
        Native result with fingerprints, bindings and asserted/inferred evidence.
        Zero matches is a successful recognition run.

    Raises:
        ConfigError: Unsupported profile, missing vocabulary or reserved role IRIs.

    References:
        PAT-INT-03, PAT-INT-04, PAT-INT-06.
    """
    validate_vocabulary(p, knowledge, modules)
    profile=profile or p['metadata']['inference']; require(profile in ['none','rdfs-chain'],'Unknown profile')
    query,names=compile_query(p); graph=project if profile=='none' else materialize(project,knowledge)
    require(not any(str(x).startswith(n) for t in project for x in t if isinstance(x,URIRef) for n in p['namespaces']),'Project contains reserved pattern namespace')
    project_ids={s for s,p,o in project if isinstance(s,URIRef)}|{o for s,p,o in project if isinstance(o,URIRef)}
    # exclude vocabulary individuals from variable bindings even when referenced by project
    vocabulary_ids={s for s,p,o in knowledge if isinstance(s,URIRef)}
    matches=[]
    for row in selective_query(graph,query):
        values={r:row[i] for i,r in enumerate(names)}
        if any(v not in project_ids or v in vocabulary_ids for v in values.values()):
            continue
        bindings={str(r):rdf_term(v) for r,v in values.items()}; evidence=[]
        for t in triples(p['graph']):
            s,pr,o=(values.get(x,x) for x in t)
            evidence.append({'subject':str(s),'predicate':str(pr),'object':rdf_term(o),'origin':'asserted' if (s,pr,o) in project else 'inferred'})
        matches.append({'id':digest([p['metadata']['iri'],bindings]),'bindings':bindings,'evidence':evidence})
    matches.sort(key=lambda m:m['id'])
    return {'schemaVersion':'0.2','engineVersion':'0.2','pattern':p['metadata']['iri'],'status':'executed','inference':profile,'ancestors':p['ancestors'],'requires':sorted(p['modules']),'definitionFingerprint':digest([nt(p['graph']),query,p['metadata'],p['ancestors'],sorted(p['modules'])]),'projectFingerprint':digest(nt(to_canonical_graph(project))), 'knowledgeFingerprint':digest(nt(to_canonical_graph(knowledge))),'matchCount':len(matches),'matches':matches,'diagnostics':[]}

def main() -> int:
    """Run the standalone CLI and return zero on success or one on failure."""
    a=argparse.ArgumentParser(description=__doc__); a.add_argument('--catalog',nargs='+',required=True); a.add_argument('--pattern',required=True); a.add_argument('--project',nargs='+',required=True); a.add_argument('--knowledge',nargs='+',required=True); a.add_argument('--module',action='append',required=True); a.add_argument('--experimental',action='store_true'); a.add_argument('--inference',choices=['none','rdfs-chain']); a.add_argument('--out-dir',type=Path); args=a.parse_args()
    try:
        registry=discover(args.catalog); p=resolve(registry,args.pattern,args.experimental); project=read_graph(args.project); knowledge=read_graph(args.knowledge)
        # refuse pattern roles appearing as concrete project data
        result=run_pattern(p,project,knowledge,args.module,args.inference)
        result['knowledgeFiles']=[{'name':Path(x).name,'sha256':hashlib.sha256(Path(x).read_bytes()).hexdigest()} for x in args.knowledge]
        result['projectFiles']=[{'name':Path(x).name,'sha256':hashlib.sha256(Path(x).read_bytes()).hexdigest()} for x in args.project]
        output=json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
        if args.out_dir:
            args.out_dir.mkdir(parents=True,exist_ok=True)
            artifacts={'resolved.ttl':nt(p['graph']),'query.rq':compile_query(p)[0],'result.json':output}
            # Never overwrite an input; output paths must be explicit.
            inputs={Path(x).resolve() for x in args.project+args.knowledge}|{path.resolve() for _,path in registry.values()}
            require(not any((args.out_dir/name).resolve() in inputs for name in artifacts),'Output would overwrite input')
            for name,data in artifacts.items():
                (args.out_dir/name).write_text(data,encoding='utf-8',newline='\n')
        print(output,end=''); return 0
    except ConfigError as e:
        print(json.dumps({'schemaVersion':'0.2','status':'configuration-error','diagnostics':[{'message':str(e)}]})); return 1
    except Exception as e:
        print(json.dumps({'schemaVersion':'0.2','status':'execution-error','diagnostics':[{'message':str(e)}]})); return 1
if __name__=='__main__': sys.exit(main())
