/** VS-DOCS-28–31: editor interaction through testable ports. */
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {runView, chooseViewSource, sourceChoices, summarizeView} = require('../out/view_flow.js');

const header = {token:'t', revision:42, scope:'complete', coverageComplete:true,
    unresolvedIdentityPaths:[]};
const doc = {projectPath:'X/X-001.md', uri:'file:///X/X-001.md', identifier:'X-001',
    category:'X', title:'Synthetic', projectDocument:false};
const context = {...header, documents:[doc], categories:['X'], perspectives:['custom'],
    excludedPaths:['notes.md'], modelSources:['X/X-001.md','extra.ttl']};
const item = {...doc, included:true, role:'primary', nature:'security',
    exclusion:null, baseExclusion:null, explicit:true, walkContributions:[], contextFor:[]};
const excluded = {...item, projectPath:'Y/Y-001.md', uri:'file:///Y/Y-001.md',
    identifier:'Y-001', included:false, role:null, exclusion:'nature-mismatch'};
const selection = {perspective:'custom', items:[item,excluded], walks:[], contextWalks:[]};
const source = {projectPath:'extra.ttl',uri:'file:///extra.ttl',role:'project',status:'ready',error:null};
const composition = {...header, mode:'project', selection:null, sources:[source],
    rdfComplete:true, availableTripleCount:1, requiresPartialConfirmation:false,
    query:null, turtle:'<urn:a> <urn:b> <urn:c> .\n', tripleCount:1,
    origins:[{projectPath:'extra.ttl',tripleCount:1,regions:[{start:{line:2},end:{line:3}}]}]};
const selectionAnswers = [['X/X-001.md'], ['ancestors','dependents'], '2','',
    'filter',['X'],'perspective:custom'];

function fixture(answers, options={}) {
    const calls = [];
    let contextIndex = 0;
    const next = () => {
        assert.ok(answers.length, 'unexpected prompt');
        return answers.shift();
    };
    return {calls, port:{
        async request(method, params) {
            calls.push([method,params]);
            if (method === 'ddta/documentationViewContext') {
                return options.contexts?.[contextIndex++] ?? context;
            }
            if (method === 'ddta/documentationSelection') return {...header,...selection};
            if (method === 'ddta/documentationComposition') {
                if (options.fail) throw new Error('stale');
                const result = {...composition, mode:params.mode,
                    selection:params.selection ? selection : null,query:params.query};
                if (options.partial && !params.allowPartial) {
                    return {...result, rdfComplete:false,requiresPartialConfirmation:true,
                        turtle:null,tripleCount:null};
                }
                return {...result, rdfComplete:!options.partial};
            }
            throw new Error(method);
        },
        async pick(items) {
            const answer = next();
            if (answer !== undefined) assert.ok(items.some(i=>i.key===answer), answer);
            return answer;
        },
        async pickMany(items) {
            const answer = next();
            if (answer !== undefined) assert.ok(answer.every(key=>items.some(i=>i.key===key)));
            return answer;
        },
        async input() {return next();},
        async confirmPartial(result) {
            assert.equal(result.requiresPartialConfirmation,true);
            assert.equal(result.turtle,null);
            return next();
        },
        async confirmStaleSource(path) {assert.ok(path); return next();},
    }};
}

test('dynamic selection, separate bounded walks, category and perspective', async ()=>{
    const f=fixture([...selectionAnswers]);
    const view=await runView(f.port,'selection');
    assert.equal(view.kind,'selection');
    assert.deepEqual(f.calls[1],['ddta/documentationSelection',{token:'t',selection:{
        paths:['X/X-001.md'],walks:[
            {seeds:['X/X-001.md'],direction:'ancestors',maxDepth:2},
            {seeds:['X/X-001.md'],direction:'dependents',maxDepth:null}],
        categories:['X'],includeProjectDocument:true,perspective:'custom'}}]);
    assert.match(summarizeView(view),/primary/);
    assert.match(summarizeView(view),/nature-mismatch/);
    assert.equal(sourceChoices(view).length,2);
});
test('project composition is explicit and retains exact Turtle',async ()=>{
    const f=fixture(['project','']);
    const view=await runView(f.port,'composition');
    assert.deepEqual(f.calls[1],['ddta/documentationComposition',{
        token:'t',mode:'project',selection:null,query:null,allowPartial:false}]);
    assert.equal(view.result.turtle,composition.turtle);
    assert.match(summarizeView(view),/Original region starts on line 3/);
});
test('document composition passes exact query to native service',async ()=>{
    const query='CONSTRUCT {?s ?p ?o} WHERE {?s ?p ?o}';
    const f=fixture(['documents',...selectionAnswers,query]);
    const view=await runView(f.port,'composition');
    assert.equal(view.result.query,query);
    assert.equal(f.calls[1][1].selection.perspective,'custom');
});
test('partial RDF requires confirmation, same token and selection on retry',async ()=>{
    const f=fixture(['project','',true],{partial:true});
    const view=await runView(f.port,'composition');
    assert.equal(view.result.rdfComplete,false);
    assert.deepEqual(f.calls[2][1],{...f.calls[1][1],allowPartial:true});
    assert.match(summarizeView(view),/PARTIAL RDF/);
});
test('declining partial composition reveals no preview',async ()=>{
    const f=fixture(['project','',false],{partial:true});
    assert.equal(await runView(f.port,'composition'),undefined);
    assert.equal(f.calls.length,2);
});
test('cancelled selection or query does not invoke composition',async ()=>{
    for(const answers of [[undefined],['documents',undefined],['project',undefined]]) {
        const f=fixture(answers);
        assert.equal(await runView(f.port,'composition'),undefined);
        assert.equal(f.calls.length,1);
    }
});
test('invalid depth never requests selection',async ()=>{
    const f=fixture([['X/X-001.md'],['ancestors'],'-1']);
    await assert.rejects(runView(f.port,'selection'),/depth/);
    assert.equal(f.calls.length,1);
});
test('stale server response fails without showing a view',async ()=>{
    const f=fixture(['project',''],{fail:true});
    await assert.rejects(runView(f.port,'composition'),/stale/);
});
test('source navigation uses native URI and rechecks token',async ()=>{
    const f=fixture([source.uri]);
    assert.equal(await chooseViewSource(f.port,{kind:'composition',result:composition}),source.uri);
    assert.equal(f.calls[0][0],'ddta/documentationViewContext');
});
test('stale source can open current path with explicit acknowledgement',async ()=>{
    const newer={...context, token:'new'};
    const f=fixture([source.uri,true],{contexts:[newer,newer]});
    assert.equal(await chooseViewSource(f.port,{kind:'composition',result:composition}),source.uri);
    assert.equal(f.calls.length,2);
});
test('removed or changing source and declined stale confirmation are safe',async ()=>{
    const view={kind:'composition',result:composition};
    const newer={...context,token:'new'};
    const removed=fixture([source.uri],{contexts:[{...newer,modelSources:[]}]});
    await assert.rejects(chooseViewSource(removed.port,view),/no longer observed/);
    const changed=fixture([source.uri,true],{contexts:[newer,{...newer,token:'again'}]});
    await assert.rejects(chooseViewSource(changed.port,view),/changed again/);
    const declined=fixture([source.uri,false],{contexts:[newer]});
    assert.equal(await chooseViewSource(declined.port,view),undefined);
});
