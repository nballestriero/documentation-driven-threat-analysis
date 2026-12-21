/** VIS-INT02: independent modules, exact class edits, persistence and reset. */
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {VisualizationState,readMenu,CUSTOM}=require('../out/visualization_state.js');
const {iri,menu}=require('./visualization_fixture.cjs');

const state=()=>new VisualizationState(readMenu(menu()),undefined);
const term=(s,field,iri,checked)=>s.apply({kind:'term',tab:s.presentation().active,field,iri,checked});
const select=(s,id)=>s.apply({kind:'select',id});
test('module visibility is independent of class and relation selection, including inactive specialists',()=>{
    const s=state();
    assert.equal(s.configuration().view.visibleModules,null);
    assert.equal(s.apply({kind:'module',tab:'complete',id:'extra',checked:false}),true);
    assert.deepEqual(s.configuration().view.visibleModules,['core']);
    assert.equal(s.configuration().view.classes.include,null);
    assert.equal(s.configuration().view.classes.exclude.length,0);
    assert.equal(term(s,'classes',iri('SpecialFunction'),false),false);
    assert.equal(term(s,'classes',iri('Process'),false),true);
    assert.deepEqual(s.configuration().view.classes.exclude,[iri('Process')]);
    assert.equal(s.apply({kind:'module',tab:'complete',id:'extra',checked:true}),true);
    assert.deepEqual(s.configuration().view.classes.exclude,[iri('Process')]);
    assert.equal(s.presentation().modules[1].classes[0].checked,true);
    assert.equal(term(s,'properties',iri('relation'),false),true);
    assert.deepEqual(s.configuration().view.properties.exclude,[iri('relation')]);
});

test('effective subclass bounds become exact only on an explicit class edit',()=>{
    const s=state();select(s,'contracts');
    const before=s.configuration();
    assert.equal(before.view.classes.includeSubclasses,true);
    assert.equal(s.presentation().modules[1].classes[0].checked,true);
    term(s,'properties',iri('relation'),false);
    assert.equal(s.configuration().view.classes.includeSubclasses,true);
    term(s,'classes',iri('Function'),false);
    assert.deepEqual(s.configuration().view.classes.include,[iri('SpecialFunction')]);
    assert.deepEqual(s.configuration().view.classes.exclude,[iri('Function')]);
    assert.equal(s.configuration().view.classes.includeSubclasses,false);
    assert.equal(s.presentation().modules[1].classes[0].checked,true);
    s.apply({kind:'reset',tab:'contracts'});
    assert.deepEqual(s.configuration(),before);
});

test('independent edits, custom copy and workspace roundtrip preserve declarative base',()=>{
    const s=state();select(s,'functional');
    term(s,'classes',iri('Process'),true);
    const edited=s.configuration();
    s.apply({kind:'copy',tab:'functional'});
    assert.equal(s.presentation().active,CUSTOM);
    assert.deepEqual(s.configuration(),edited);
    term(s,'classes',iri('SpecialFunction'),false);
    select(s,'functional');assert.deepEqual(s.configuration(),edited);
    select(s,CUSTOM);
    const saved=s.saved();
    const restored=new VisualizationState(menu(),JSON.parse(JSON.stringify(saved)));
    assert.deepEqual(restored.configuration(),s.configuration());
    assert.equal(restored.presentation().active,CUSTOM);
    assert.equal(restored.apply({kind:'term',tab:'functional',field:'classes',iri:iri('Process'),checked:false}),false);
    assert.equal(restored.apply({kind:'term',tab:CUSTOM,field:'classes',iri:'unknown',checked:false}),false);
    restored.apply({kind:'reset',tab:CUSTOM});
    assert.deepEqual(restored.configuration().view.classes.exclude,[iri('Process')]);
    assert.equal(restored.configuration().view.classes.excludeSubclasses,true);
});
test('invalid saved state resets, removed presets default, obsolete menu rejected',()=>{
    assert.throws(()=>readMenu({...menu(),contractVersion:1}),/Invalid/);
    const s=state();select(s,'contracts');
    const changed=menu();changed.presets=changed.presets.filter(p=>p.id!=='contracts');
    assert.equal(new VisualizationState(changed,s.saved()).presentation().active,'complete');
    assert.equal(new VisualizationState(menu(),{contractVersion:99}).presentation().active,'complete');
});
