/** VIS-INT02: latest Turtle wins, view changes never recompose documents. */
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {VisualizationFlow} = require('../out/visualization_flow.js');
const {menu,result,iri}=require('./visualization_fixture.cjs');
const source = revision => ({mediaType:'text/turtle',content:'revision '+revision,revision,baseIri:null});
const turn = () => new Promise(resolve=>setImmediate(resolve));
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
function presentation(published,views=[],saved=[]) {
    return {output:x=>published.push(x),view:x=>views.push(x),persist:x=>saved.push(x)};
}

test('lazy activation, exact Turtle, independent preset and reload', async()=>{
    const calls=[], published=[], views=[], saved=[];
    const flow=new VisualizationFlow({request:async(method,params)=>{
        calls.push({method,params});
        return method==='ddta/visualizationViews'?menu():result(params);
    }}, presentation(published,views,saved),undefined);
    await flow.refresh(source('a'));
    assert.equal(calls.length,0);
    await flow.open();
    assert.deepEqual(calls.map(c=>c.method),['ddta/visualizationViews','ddta/visualize']);
    assert.deepEqual(calls[1].params.source,source('a'));
    assert.match(published.at(-1).mermaid,/revision a/);
    await flow.action({kind:'select',id:'functional'},true);
    assert.deepEqual(calls.at(-1).params.configuration.view.classes.exclude,[iri('Process')]);
    assert.deepEqual(calls.at(-1).params.source,source('a'));
    flow.invalidate('Broken Turtle');
    assert.match(published.at(-1).message,/Broken Turtle/);
    const count=calls.length;
    await flow.action({kind:'select',id:'complete'},true);
    assert.equal(calls.length,count);
    await flow.refresh(source('b'));
    flow.pause();
    await flow.refresh(source('c'));
    assert.match(published.at(-1).message,/Reloading/);
    await flow.reload();
    assert.match(published.at(-1).mermaid,/revision c/);
    assert.equal(calls.filter(c=>c.method==='ddta/visualizationViews').length,2);
    assert.equal(saved.at(-1).active,'complete');
    flow.dispose();
});

test('out-of-order responses and invalidation never show a stale graph',async()=>{
    const pending=[],published=[];
    const flow=new VisualizationFlow({request:(method,params)=>method==='ddta/visualizationViews'
        ?Promise.resolve(menu()):new Promise(resolve=>pending.push(()=>resolve(result(params))))},
        presentation(published),undefined);
    await flow.open();
    const first=flow.refresh(source('first'));
    await turn();
    const second=flow.refresh(source('second'));
    await turn();
    pending[1](); await second;
    pending[0](); await first;
    assert.match(published.at(-1).mermaid,/revision second/);
    const third=flow.refresh(source('third'));
    await turn(); flow.invalidate('Incomplete');
    pending[2](); await third;
    assert.match(published.at(-1).message,/Incomplete/);
    assert.equal(published.at(-1).mermaid,null);
});

test('mismatched result rejected; removed saved preset defaults safely',async()=>{
    let request;const published=[];
    const flow=new VisualizationFlow({request:async(method,p)=>{
        if(method==='ddta/visualizationViews')return menu();
        request=p;
        return {...result(p),revisions:{sourceToken:'wrong',knowledge:p.knowledgeRevision}};
    }}, presentation(published),{contractVersion:1,active:'removed',overrides:{},custom:{base:'complete',changes:{}}});
    await flow.refresh(source('current')); await flow.open();
    assert.equal(request.configuration.view.classes.include,null);
    assert.match(published.at(-1).message,/Uncorrelated/);
    assert.equal(published.at(-1).mermaid,null);
    assert.equal(await flow.action({kind:'select',id:'unknown'},true),false);
});

test('rapid checkboxes coalesce and closed panel stops work',async()=>{
    const calls=[],published=[];
    const flow=new VisualizationFlow({request:async(method,p)=>{
        calls.push(method);return method==='ddta/visualizationViews'?menu():result(p);
    }},presentation(published),undefined);
    await flow.refresh(source('a'));await flow.open();
    await flow.action({kind:'term',tab:'complete',field:'classes',iri:iri('Process'),checked:false});
    await flow.action({kind:'term',tab:'complete',field:'classes',iri:iri('Function'),checked:false});
    assert.equal(published.at(-1).mermaid,null);
    await delay(180);
    assert.equal(calls.filter(c=>c==='ddta/visualize').length,2);
    flow.close();await flow.refresh(source('b'));
    assert.equal(calls.filter(c=>c==='ddta/visualize').length,2);
    await flow.open();
    assert.match(published.at(-1).mermaid,/revision b/);
    flow.dispose();
});
