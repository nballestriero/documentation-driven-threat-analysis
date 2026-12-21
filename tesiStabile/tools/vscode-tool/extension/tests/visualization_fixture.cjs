/** Synthetic transport objects for VIS-INT02 editor tests; not ontology logic. */
const iri = name => 'urn:fixture:'+name;
const filter = (include=null,exclude=[]) => ({include,exclude});
const classFilter = (include=null,exclude=[],includeSubclasses=false,excludeSubclasses=false) =>
    ({...filter(include,exclude),includeSubclasses,excludeSubclasses});
const view = (classes=classFilter()) => ({
    schema:'ddta-visualization-view-v2',visibleModules:null,classes,properties:filter(),
    individuals:filter(),characterizations:filter(),focus:null,query:null,variants:{},
    specializationPolicy:'strict',excludedElementPolicy:'omit',validationPolicy:'report',projectionMode:'association',
});
const terms = (names,categories) => names.map(name=>({iri:iri(name),name,categories,editable:true,reason:''}));
const menu = () => ({contractVersion:2,defaultPreset:'complete',knowledgeRevision:'knowledge-a',presets:[
    {id:'complete',name:'Complete',description:'All',view:view(),render:{format:'mermaid',options:{}},classBounds:classFilter(),selectionError:null},
    {id:'functional',name:'Functional',description:'Functions',view:view(classFilter(null,[iri('Process')],false,true)),
        render:{format:'mermaid',options:{}},classBounds:classFilter(null,[iri('Process'),iri('SpecialProcess')]),selectionError:null},
    {id:'contracts',name:'Contracts',description:'Contracts',view:view(classFilter([iri('Function')],[],true,true)),
        render:{format:'mermaid',options:{}},classBounds:classFilter([iri('Function'),iri('SpecialFunction')]),selectionError:null},
],modules:[
    {id:'core',active:true,hasGuide:true,classes:terms(['Function','Process'],['class']),properties:terms(['relation'],['object-property'])},
    {id:'extra',active:false,hasGuide:false,classes:terms(['SpecialFunction','SpecialProcess'],['class']),properties:terms(['other'],['datatype-property'])},
]});
const result = p => ({schema:'ddta-visualization-result-v3',requestId:p.requestId,status:'success',
    revisions:{sourceToken:p.source.revision,knowledge:p.knowledgeRevision},artifacts:[{format:'mermaid',content:'graph TD\n'+p.source.content}],
    diagnostics:[]});
module.exports={iri,menu,view,result};
