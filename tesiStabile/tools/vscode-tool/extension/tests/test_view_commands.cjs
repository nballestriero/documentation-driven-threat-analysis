/** VS-DOCS-29–31: mock VS Code boundary; no real editor or filesystem writes. */
const {test} = require('node:test');
const assert = require('node:assert/strict');
const Module = require('node:module');

const header = {contractVersion:1, token:'t', revision:42, scope:'complete', coverageComplete:true,
    unresolvedIdentityPaths:[]};
const catalog = {...header,documents:[],cycles:[],defaultContext:null,categories:[],perspectives:[],
    excludedPaths:[],modelSources:['extra.ttl']};
const source = {projectPath:'extra.ttl',uri:'file:///extra.ttl',role:'project',status:'ready',error:null,bufferVersion:null};
const result = {...header,mode:'project',selection:null,sources:[source],rdfComplete:true,
    availableTripleCount:1,requiresPartialConfirmation:false,query:null,
    turtle:'<urn:a> <urn:b> <urn:c> .\n',tripleCount:1,origins:[],assertionOrigins:[]};

function uri(value) {
    return {scheme:value.scheme, path:value.path,
        toString:()=>value.scheme+':'+value.path+'?'+value.query};
}

function fixture(answers, partial=false) {
    const commands = new Map(), providers = new Map(), shown = [], notices = [];
    let onClose;
    const window = {
        activeTextEditor:undefined,
        async showQuickPick(items) {
            assert.ok(answers.length);
            const key=answers.shift();
            return items.find(item=>item.key===key);
        },
        async showInputBox() {return answers.shift();},
        async showWarningMessage(...args) {notices.push(args[0]); return answers.shift();},
        async showErrorMessage(message) {throw new Error(message);},
        async showTextDocument(document,options) {
            shown.push({document,options}); window.activeTextEditor={document};
        },
    };
    const vscode = {
        Uri:{from:uri,parse:text=>({scheme:'file',toString:()=>text})},
        ViewColumn:{Active:-1,Beside:-2},
        window,
        workspace:{
            registerTextDocumentContentProvider(scheme,provider) {providers.set(scheme,provider);return {};},
            onDidCloseTextDocument(callback) {onClose=callback;return {};},
            async openTextDocument(value) {
                if(value.scheme==='file') return {uri:value};
                return {uri:value,text:providers.get(value.scheme).provideTextDocumentContent(value)};
            },
        },
        commands:{registerCommand(name,action) {commands.set(name,action);return {};}},
    };
    const load=Module._load;
    try {
        Module._load=(name,...args)=>name==='vscode'?vscode:load(name,...args);
        delete require.cache[require.resolve('../out/view_commands.js')];
        const {registerViewCommands}=require('../out/view_commands.js');
        registerViewCommands({subscriptions:[]},{
            async sendRequest(method,params) {
                assert.equal(params.contractVersion,1);
                if(method==='ddta/documentationViewContext') return catalog;
                assert.equal(method,'ddta/documentationComposition');
                if(partial && !params.allowPartial) return {...result,rdfComplete:false,
                    requiresPartialConfirmation:true,turtle:null,tripleCount:null,
                    sources:[{...source,status:'incomplete',error:'parse error'}]};
                return result;
            },
        });
    } finally {Module._load=load;}
    return {commands,providers,shown,notices,close:document=>onClose(document)};
}

test('virtual Turtle and evidence are separate provider documents, original opens as file',async ()=>{
    const f=fixture(['project','',source.uri]);
    await f.commands.get('ddta.composeTurtle')();
    assert.equal(f.shown.length,2);
    const turtle=f.shown[0].document, summary=f.shown[1].document;
    assert.equal(turtle.uri.scheme,'ddta-view');
    assert.equal(turtle.text,result.turtle);
    assert.match(turtle.uri.path,/\.ttl$/);
    assert.equal(summary.uri.scheme,'ddta-view');
    assert.match(summary.text,/RDF acquisition complete: true/);
    await f.commands.get('ddta.openViewSource')();
    assert.equal(f.shown[2].document.uri.toString(),source.uri);
    const provider=f.providers.get('ddta-view');
    f.close(turtle);
    assert.throws(()=>provider.provideTextDocumentContent(turtle.uri),/Unknown DDTA view/);
    assert.equal(provider.provideTextDocumentContent(summary.uri),summary.text);
});
test('declining partial composition opens no virtual documents',async ()=>{
    const f=fixture(['project','',undefined],true);
    await f.commands.get('ddta.composeTurtle')();
    assert.equal(f.shown.length,0);
    assert.match(f.notices[0],/incomplete or unavailable/);
});
