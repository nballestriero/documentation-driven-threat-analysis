"""Read-only reference comparison over in-memory RDF graphs (CORE vocabulary)."""
from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import XSD
D = Namespace('https://w3id.org/ddta/core#')


def compare(project: Graph, knowledge: Graph, function: URIRef, *, mode='explore', reference=None, limit=10000):
    """Return JSON-ready evidence; never infer adoption or mutate either graph."""
    if mode not in ('explore', 'explicit') or limit < 1:
        raise ValueError('invalid comparison options')
    result = dict(function=str(function), mode=mode, comparisons=[], diagnostics=[])
    context=None
    def diag(code, subject, severity='information', **evidence):
        messages={
            'NO-SEMANTIC-OVERLAP':'Declared content types do not provide correspondence evidence for this reference.',
            'SHARED-IDENTITY-NOT-PRESERVED':'The same reference element has distinct, uniquely supported concrete identities at its occurrences.',
            'STRUCTURE-DIFFERENCE':'Compatible content is documented at a different structural position.',
            'MISSING':'Required reference element has no supported correspondence at this position.',
            'ADDITIONAL-INPUT':'Input element is additional relative to this reference.',
            'ADDITIONAL-OUTPUT':'Output element is additional relative to this reference.',
            'CARDINALITY':'Concrete cardinality extends the reference interval.',
            'CARDINALITY-UNKNOWN':'At least one cardinality bound is undocumented.',
        }
        d=dict(code='DDTA-RC-'+code, severity=severity,
            source='reference-contract-comparison', message=messages.get(code,code.replace('-', ' ').lower()), subject=str(subject), evidence=evidence, location=None,
            conditionalOnReference=True, adoptionAsserted=False)
        if context is not None:
            d.update({k:context[k] for k in ('direction','functionType','reference','concrete')})
        result['diagnostics'].append(d)
        return d
    def objs(g,s,p): return sorted(set(g.objects(s,p)),key=str)
    def ancestors(t,p):
        seen={t}; todo=[t]
        while todo:
            for x in knowledge.objects(todo.pop(),p):
                if x not in seen: seen.add(x); todo.append(x)
        return seen
    def types(g,e): return set(g.objects(e,D.hasContentType))
    def compatible(r,c):
        rt=types(knowledge,r); ct=types(project,c)
        closure=set().union(*(ancestors(t,D.specializesContentType) for t in ct))
        return bool(rt and rt <= closure)
    def tree(g,contract):
        rows=[]
        def visit(parent,path,prop):
            for e in objs(g,parent,prop):
                if e in path: raise ValueError('cyclic contract structure')
                if len(rows)>=limit: raise ValueError('structure limit exceeded')
                new=path+(e,); rows.append(new); visit(e,new,D.hasSubContractElement)
        visit(contract,(),D.hasContractElement); return rows
    def bound(g,e,p):
        v=objs(g,e,p)
        if not v: return None
        if len(v)!=1 or not isinstance(v[0],Literal) or v[0].datatype!=XSD.nonNegativeInteger and v[0].datatype!=XSD.integer or type(v[0].toPython()) is not int or v[0].toPython()<0:
            raise ValueError('invalid cardinality: '+str(e))
        return v[0].toPython()
    def card(r,c,reference_path,concrete_path):
        paths=dict(referencePath=list(map(str,reference_path)),concretePath=list(map(str,concrete_path)))
        for g,e in [(knowledge,r),(project,c)]:
            lo,hi=bound(g,e,D.minOccurs),bound(g,e,D.maxOccurs)
            if lo is not None and hi is not None and lo>hi: raise ValueError('inverted cardinality: '+str(e))
        for p,lower in [(D.minOccurs,True),(D.maxOccurs,False)]:
            rv,cv=bound(knowledge,r,p),bound(project,c,p)
            if rv is None or cv is None: diag('CARDINALITY-UNKNOWN',c,property=str(p),reference=rv,actual=cv,**paths)
            elif (cv<rv if lower else cv>rv): diag('CARDINALITY',c,'warning',property=str(p),reference=rv,actual=cv,**paths)
    declared=objs(project,function,D.hasFunctionType)
    alltypes=set().union(*(ancestors(t,D.specializesFunctionType) for t in declared))
    # Per-direction most specific reference; retain incomparable types separately.
    jobs=[]
    coverage={}
    for direction,rp,cp in [('input',D.hasReferenceInputContract,D.hasInputContract),('output',D.hasReferenceOutputContract,D.hasOutputContract)]:
        context=None
        owners={t:objs(knowledge,t,rp) for t in alltypes if objs(knowledge,t,rp)}
        actual=objs(project,function,cp)
        if len(actual)>1: diag('INVALID-STRUCTURE',function,reason='multiple concrete contracts',direction=direction); continue
        for t in sorted(owners,key=str):
            context=None
            if reference is None and any(t!=u and t in ancestors(u,D.specializesFunctionType) and u not in ancestors(t,D.specializesFunctionType) for u in owners): continue
            if len(owners[t])!=1: diag('INVALID-STRUCTURE',t,reason='multiple reference contracts'); continue
            ref=owners[t][0]
            if reference is not None and str(ref)!=str(reference): continue
            entry=dict(direction=direction,functionType=str(t),reference=str(ref),concrete=str(actual[0]) if actual else None,matches=[],status='available')
            result['comparisons'].append(entry)
            context=entry
            if not actual: diag('REFERENCE-AVAILABLE',function,'hint',direction=direction,reference=str(ref)); continue
            try: rr,cc=tree(knowledge,ref),tree(project,actual[0])
            except (ValueError,RecursionError) as e: diag('INVALID-STRUCTURE',actual[0],reason=str(e)); entry['status']='unresolved'; continue
            if not any(types(project,p[-1]) for p in cc): entry['status']='not-adopted'; continue
            if not any(compatible(r[-1],c[-1]) for r in rr for c in cc):
                entry['status']='no-evidence'
                diag('NO-SEMANTIC-OVERLAP',actual[0],referenceTypes=sorted({str(t) for r in rr for t in types(knowledge,r[-1])}),concreteTypes=sorted({str(t) for c in cc for t in types(project,c[-1])}))
                continue
            jobs.append((entry,rr,cc))
    context=None
    if reference is not None and not result['comparisons']:
        diag('REFERENCE-NOT-AVAILABLE',function,reference=str(reference))
    # Match each reference family jointly across directions, preserving RDF identity.
    for family in sorted({j[0]['functionType'] for j in jobs}):
        group=[j for j in jobs if j[0]['functionType']==family]
        items=[(i,r) for i,(_,rr,_) in enumerate(group) for r in rr]
        candidates={ (i,r):[c for c in group[i][2] if len(c)==len(r) and (compatible(r[-1],c[-1]) or not types(knowledge,r[-1]) or not types(project,c[-1]))] for i,r in items }
        best=-1; solutions=[]; visits=0
        def search(k,m,identity,reverse,score):
            nonlocal visits,best,solutions
            visits+=1
            if visits>limit: raise OverflowError
            if k==len(items):
                if score>best: best=score; solutions=[]
                if score==best: solutions.append(dict(m))
                return
            i,r=items[k]; key=(i,r)
            for c in candidates[key]:
                if len(r)>1 and m.get((i,r[:-1]))!=c[:-1]: continue
                if r[-1] in identity and identity[r[-1]]!=c[-1] or c[-1] in reverse and reverse[c[-1]]!=r[-1]: continue
                if any(j==i and v==c for (j,_),v in m.items()): continue
                m[key]=c
                # Prefer actual semantic evidence over untyped structural possibilities.
                search(k+1,m,{**identity,r[-1]:c[-1]},{**reverse,c[-1]:r[-1]},score+(len(items)+1 if compatible(r[-1],c[-1]) else 1))
                del m[key]
            search(k+1,m,identity,reverse,score)
        try: search(0,{}, {},{},0)
        except (OverflowError,RecursionError):
            for entry,_,_ in group:
                context=entry; entry['status']='unresolved'; diag('MATCH-LIMIT',entry['reference'])
            continue
        # A specific identity conflict requires unique semantic candidates at
        # supported structural positions, not merely a low matching score.
        local={}
        for i,r in items:
            possible=[c for c in candidates[i,r] if compatible(r[-1],c[-1]) and (len(r)==1 or all(m.get((i,r[:-1]))==c[:-1] for m in solutions))]
            if len(possible)==1: local[i,r]=possible[0]
        conflicts={}
        for node in sorted({r[-1] for i,r in local},key=str):
            occurrences=[(i,r,c) for (i,r),c in local.items() if r[-1]==node]
            if len({c[-1] for _,_,c in occurrences})>1:
                evidence=[dict(direction=group[i][0]['direction'],reference=group[i][0]['reference'],referencePath=list(map(str,r)),concretePath=list(map(str,c))) for i,r,c in occurrences]
                for i,r,c in occurrences: conflicts[i,r]=evidence
        for i,(entry,rr,cc) in enumerate(group):
            context=entry
            entry['status']='compared' if mode=='explicit' else 'explored'
            used=set()
            for r in rr:
                choices={m.get((i,r)) for m in solutions}; used.update(c for c in choices if c is not None)
                if (i,r) in conflicts:
                    diag('SHARED-IDENTITY-NOT-PRESERVED',r[-1],'warning',occurrences=conflicts[i,r],referencePath=list(map(str,r)))
                    # No confirmed match for a conflicting occurrence. The
                    # local candidates remain possible, not additional data.
                    used.add(local[i,r]); continue
                if len(choices)>1:
                    diag('AMBIGUOUS',r[-1],candidates=sorted({str(c[-1]) for c in choices if c is not None}),candidatePaths=sorted([list(map(str,c)) for c in choices if c is not None]),referencePath=list(map(str,r)),unmatchedPossible=None in choices); continue
                c=next(iter(choices))
                if c is None:
                    if len(r)==1 or all(m.get((i,r[:-1])) is not None for m in solutions):
                        try: minimum=bound(knowledge,r[-1],D.minOccurs)
                        except ValueError as e: diag('INVALID-STRUCTURE',r[-1],reason=str(e)); continue
                        elsewhere=[v for v in cc if compatible(r[-1],v[-1]) and (len(v)!=len(r) or (len(r)>1 and all(m.get((i,r[:-1]))!=v[:-1] for m in solutions)))]
                        if elsewhere:
                            diag('STRUCTURE-DIFFERENCE',r[-1],'warning',referencePath=list(map(str,r)),concretePaths=[list(map(str,v)) for v in elsewhere],requiredAtReferencePosition=minimum!=0)
                        elif minimum!=0:
                            diag('MISSING' if minimum is not None else 'CARDINALITY-UNKNOWN',r[-1],'warning' if minimum is not None else 'information',referencePath=list(map(str,r)))
                    continue
                if compatible(r[-1],c[-1]):
                    entry['matches'].append(dict(referencePath=list(map(str,r)),concretePath=list(map(str,c)),evidence='compatibleContentType'))
                    try: card(r[-1],c[-1],r,c)
                    except ValueError as e: diag('INVALID-STRUCTURE',c[-1],reason=str(e))
                elif types(knowledge,r[-1]) and not types(project,c[-1]) and all(any(compatible(q[-1],v[-1]) for (j,q),v in m.items() if j==i) for m in solutions):
                    diag('CONTENT-TYPE-SUGGESTION',c[-1],'hint',reference=str(r[-1]),types=sorted(map(str,types(knowledge,r[-1]))))
            coverage[(entry['direction'],entry['functionType'],entry['reference'])]=(set(cc),used,{tuple(v['concretePath']) for v in entry['matches']})
            for c in cc:
                if c not in used:
                    linked=[d['evidence']['referencePath'] for d in result['diagnostics'] if d['code']=='DDTA-RC-STRUCTURE-DIFFERENCE' and d.get('reference')==entry['reference'] and d.get('functionType')==entry['functionType'] and d.get('direction')==entry['direction'] and list(map(str,c)) in d['evidence']['concretePaths']]
                    diag('ADDITIONAL-'+entry['direction'].upper(),c[-1],'warning',path=list(map(str,c)),relatedStructuralReferencePaths=linked)
    # Distinguish reference-relative differences from coverage by the other
    # selected references. Never combine contracts or infer global adoption.
    for d in result['diagnostics']:
        if d['code'] not in ('DDTA-RC-ADDITIONAL-INPUT','DDTA-RC-ADDITIONAL-OUTPUT'): continue
        path=tuple(d['evidence']['path']); others=[]; possible=[]; incomplete=[]
        for e in result['comparisons']:
            if e['direction']!=d['direction'] or (e['functionType'],e['reference'])==(d['functionType'],d['reference']): continue
            cov=coverage.get((e['direction'],e['functionType'],e['reference']))
            descriptor=dict(functionType=e['functionType'],reference=e['reference'])
            if cov is None: incomplete.append(descriptor); continue
            if path in cov[2]: others.append(descriptor)
            elif any(tuple(map(str,v))==path for v in cov[1]): possible.append(descriptor)
        d['evidence'].update(coveredByOtherReferences=others,possibleOtherReferences=possible,unresolvedOtherReferences=incomplete,
            coverageScope='selected-references',coverageStatus='covered-elsewhere' if others else 'possibly-covered-elsewhere' if possible else 'undetermined' if incomplete else 'not-matched-in-selected-references')
    return result
