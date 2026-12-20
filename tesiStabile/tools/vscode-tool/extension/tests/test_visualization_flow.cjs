/** VIS-INT01: latest Turtle wins, preset changes never recompose documents. */
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {VisualizationFlow} = require(process.env.DDTA_VIZ_FLOW_SOURCE || '../out/visualization_flow.js');
const menu = {contractVersion:1,defaultPreset:'complete',presets:[
    {id:'complete',name:'Complete',description:'All'},
    {id:'functional',name:'Functional',description:'Functions'},
]};
const source = revision => ({mediaType:'text/turtle',content:'revision '+revision,revision,baseIri:null});
const result = p => ({schema:'ddta-visualization-result-v3',requestId:p.requestId,status:'success',
    revisions:{sourceToken:p.source.revision},artifacts:[{format:'mermaid',content:'graph TD\n'+p.source.content}],
    diagnostics:[]});
const turn = () => new Promise(resolve=>setImmediate(resolve));

test('lazy activation, exact Turtle, independent preset and reload', async()=>{
    const calls=[], published=[];
    const flow=new VisualizationFlow({request:async(method,params)=>{
        calls.push({method,params});
        return method==='ddta/visualizationPresets'?menu:result(params);
    }}, text=>published.push(text));
    await flow.refresh(source('a'));
    assert.equal(calls.length,0);
    await flow.open();
    assert.deepEqual(calls.map(c=>c.method),['ddta/visualizationPresets','ddta/visualize']);
    assert.deepEqual(calls[1].params.source,source('a'));
    assert.match(published.at(-1),/revision a/);
    await flow.select('functional');
    assert.equal(calls.at(-1).params.presetId,'functional');
    assert.deepEqual(calls.at(-1).params.source,source('a'));
    flow.invalidate('Broken Turtle');
    assert.match(published.at(-1),/Broken Turtle/);
    const count=calls.length;
    await flow.select('complete');
    assert.equal(calls.length,count);
    await flow.refresh(source('b'));
    flow.pause();
    await flow.refresh(source('c'));
    assert.match(published.at(-1),/Reloading/);
    await flow.reload();
    assert.match(published.at(-1),/revision c/);
    assert.equal(calls.filter(c=>c.method==='ddta/visualizationPresets').length,2);
    flow.dispose();
});

test('out-of-order responses and invalidation never show a stale graph',async()=>{
    const pending=[],published=[];
    const flow=new VisualizationFlow({request:(method,params)=>method==='ddta/visualizationPresets'
        ?Promise.resolve(menu):new Promise(resolve=>pending.push(()=>resolve(result(params))))},
        text=>published.push(text));
    await flow.open();
    const first=flow.refresh(source('first'));
    await turn();
    const second=flow.refresh(source('second'));
    await turn();
    pending[1](); await second;
    pending[0](); await first;
    assert.match(published.at(-1),/revision second/);
    const third=flow.refresh(source('third'));
    await turn(); flow.invalidate('Incomplete');
    pending[2](); await third;
    assert.match(published.at(-1),/Incomplete/);
    assert.doesNotMatch(published.at(-1),/graph TD/);
});

test('mismatched result rejected; removed saved preset defaults safely',async()=>{
    let request, published;
    const flow=new VisualizationFlow({request:async(method,p)=>{
        if(method==='ddta/visualizationPresets')return menu;
        request=p;
        return {...result(p),revisions:{sourceToken:'wrong'}};
    }}, text=>published=text,'removed-preset');
    await flow.refresh(source('current')); await flow.open();
    assert.equal(request.presetId,'complete');
    assert.match(published,/Uncorrelated/);
    assert.doesNotMatch(published,/graph TD/);
    await assert.rejects(()=>flow.select('unknown'),/Unknown/);
});
