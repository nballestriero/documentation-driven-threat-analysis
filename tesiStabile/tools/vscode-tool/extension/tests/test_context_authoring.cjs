/** DOC05-E01/E02/E03: native tree/virtual document adapter without a real VS Code. */
const {test} = require('node:test');
const assert = require('node:assert/strict');
const Module = require('node:module');
const path = require('node:path');
const {pathToFileURL,fileURLToPath} = require('node:url');
const {menu:vizMenu,result:vizResult,iri:vizIri}=require('./visualization_fixture.cjs');

const root = path.resolve('synthetic-context');
const mr = 'MR/MR-001.md', dec = 'DEC/DEC-001-SEC.md', other = 'DEC/DEC-002-SEC.md';
const fr = 'FR/FR-001.md';
function uri(value) {
    return {scheme:value.split(':')[0],fsPath:value.startsWith('file:')?fileURLToPath(value):'',
        toString:()=>value};
}
function source(p) {
    return {uri:uri(pathToFileURL(path.join(root,p)).href),languageId:'markdown'};
}
function row(p,parent) {
    return {projectPath:p,uri:source(p).uri.toString(),identifier:path.basename(p,'.md'),
        title:'Synthetic',category:p.split('/')[0],projectDocument:false,parentPath:parent,
        treeStatus:parent?'attached':'root',parentChecks:[],bufferVersion:null};
}
const rows=[row(mr,null),row(dec,mr),row(other,mr),row(fr,dec)];
const header={contractVersion:1,token:'a',revision:1,scope:'complete',coverageComplete:true,
    unresolvedIdentityPaths:[]};

function emitter() {
    const listeners=new Set();
    return {event:fn=>{listeners.add(fn);return {dispose:()=>listeners.delete(fn)};},
        fire:value=>{for(const fn of listeners)fn(value);},dispose:()=>listeners.clear()};
}
const turn=()=>new Promise(resolve=>setImmediate(resolve));

const storageKey='ddta.contextPin:'+root;
function fixture(delay, stored=new Map(), initialRows=rows, preferredLayout='compact') {
    const commands=new Map(), providers=new Map(), shown=[], sourceEvents=emitter(),
        editEvents=emitter(), watchEvents=emitter(), checkboxEvents=emitter(), configurationEvents=emitter(), subscriptions=[], requests=[];
    let tree, settings={}, revision=1, incomplete=false, nextComposition, currentRows=[...initialRows];
    const warnings=[], writes=[], executions=[];
    let nextText, pickedSections, pickedPreset, failRdf=false;
    let markdownPreview=null, failMarkdownPreview=false;
    let graphPanel=null; const graphMessages=[], graphInput=emitter(), graphClosed=emitter();
    // Observe the actual delivery (or read failure), rather than polling for a
    // fixed number of short sleeps immediately after compiling the large bundle.
    let resolveRendererDelivery;
    const rendererDelivery=new Promise(resolve=>{resolveRendererDelivery=resolve;});
    async function waitRendererDelivery() {
        let timer;
        try {
            return await Promise.race([
                rendererDelivery,
                new Promise((_,reject)=>{
                    timer=setTimeout(()=>reject(new Error('Renderer resources not delivered within 15 seconds')),15000);
                }),
            ]);
        } finally {clearTimeout(timer);}
    }
    // Model VS Code Markdown preview focus behavior at the editor boundary.
    sourceEvents.event(editor=>{
        if(markdownPreview && !markdownPreview.locked && editor?.document.languageId==='markdown') {
            markdownPreview.resource=editor.document.uri;
        }
    });
    let nextStorage, failStorage=false;
    const window={
        activeTextEditor:{document:source(dec),viewColumn:1},
        visibleTextEditors:[],
        onDidChangeActiveTextEditor:sourceEvents.event,
        createTreeView(id,options) {
            assert.equal(id,'ddta.contextDocuments');
            assert.equal(options.manageCheckboxStateManually,true);
            tree={provider:options.treeDataProvider,message:'',onDidChangeCheckboxState:checkboxEvents.event,dispose(){}};
            return tree;
        },
        createWebviewPanel(type,title,column,options) {
            assert.equal(type,'ddta.contextVisualization');
            assert.equal(column.preserveFocus,true);
            assert.equal(options.enableScripts,true);
            graphPanel={title,webview:{
                cspSource:'https://example.invalid',
                asWebviewUri:v=>v, onDidReceiveMessage:graphInput.event,
                async postMessage(value){
                    graphMessages.push(value);
                    if(value.kind==='rendererAssets'||value.kind==='rendererAssetsError') {
                        resolveRendererDelivery(value);
                    }
                    return true;
                }, html:'',
            }, onDidDispose:graphClosed.event, reveal(){}, dispose(){graphClosed.fire();}};
            return graphPanel;
        },
        async showTextDocument(document,options) {
            shown.push({document,options});
            const editor={document,viewColumn:options.viewColumn};
            window.visibleTextEditors.push(editor);
            if(!options.preserveFocus) {window.activeTextEditor=editor;sourceEvents.fire(editor);}
            return editor;
        },
        async showErrorMessage(message) {throw new Error(message);},
        async showWarningMessage(message) {warnings.push(message);},
        async showQuickPick(options,settings) {
            if (!settings.canPickMany) return options.find(item=>item.id===pickedPreset);
            assert.equal(settings.canPickMany,true);
            return pickedSections===undefined?undefined:options.filter(item=>pickedSections.includes(item.key));
        },
    };
    const vscode={
        Uri:{parse:uri,joinPath:(base,...parts)=>uri(base.toString()+'/'+parts.join('/'))}, EventEmitter:class {constructor(){Object.assign(this,emitter());}},
        TreeItem:class {constructor(label,collapsibleState){Object.assign(this,{label,collapsibleState});}},
        ThemeIcon:class {constructor(id){this.id=id;}},
        TreeItemCollapsibleState:{None:0,Expanded:2}, TreeItemCheckboxState:{Unchecked:0,Checked:1}, ViewColumn:{One:1,Beside:-2},
        window,
        workspace:{
            getConfiguration(section) {
                assert.equal(section,'ddta');
                return {get(key,fallback) {
                    if(key==='composedDocumentationLayout') return preferredLayout;
                    assert.equal(key,'contextRefreshDelayMs');
                    return delay ?? fallback;
                }};
            },
            registerTextDocumentContentProvider(key,provider) {
                providers.set(key,provider);return {dispose(){}};
            },
            onDidChangeTextDocument:editEvents.event,
            onDidChangeConfiguration:configurationEvents.event,
            async openTextDocument(value) {return {uri:value,languageId:value.scheme==='ddta-context'?'turtle':'markdown'};},
        },
        commands:{
            registerCommand(id,fn){commands.set(id,fn);return {dispose(){}};},
            async executeCommand(id,...args){
                executions.push({id,args});
                if(id==='setContext') settings[args[0]]=args[1];
                if(id==='markdown.showLockedPreviewToSide'||id==='markdown.showPreviewToSide') {
                    if(failMarkdownPreview) throw new Error('test preview unavailable');
                    markdownPreview={locked:id==='markdown.showLockedPreviewToSide',resource:args[0]};
                }
            },
        },
    };
    const watcher={onDidChange:watchEvents.event,onDidCreate:watchEvents.event,onDidDelete:watchEvents.event};
    const service={async sendRequest(method,params) {
        requests.push({method,params});
        const capture={...header,revision,token:String(revision)};
        if(method==='ddta/visualizationViews') return vizMenu();
        if(method==='ddta/visualize') return vizResult(params);
        if(method==='ddta/documentationViewContext') {
            const anchor=params.anchorPath;
            return {...capture,documents:currentRows,cycles:[],categories:['MR','DEC','FR'],
                perspectives:[],excludedPaths:[],modelSources:currentRows.map(r=>r.projectPath),
                defaultContext:anchor===null?null:{anchorPath:anchor,status:'ready',
                    unresolvedPath:null,paths:(anchor===dec?[mr,dec,other,fr]:[mr,dec,other]).filter(p=>currentRows.some(r=>r.projectPath===p))}};
        }
        if(method==='ddta/documentationSelection') {
            assert.equal(params.selection.paths.length,0);
            const branch=params.selection.branches[0];
            const selected=branch===mr?[mr,dec,other,fr]:branch===dec?[dec,fr]:[branch];
            return {...capture,items:currentRows.map(r=>({...r,included:selected.includes(r.projectPath)}))};
        }
        if(method==='ddta/documentationTextComposition') {
            const result={...capture,documents:currentRows.filter(r=>params.paths.includes(r.projectPath)).map(r=>({
                ...r,heading:r.identifier,sections:[{title:'Intent',text:'Intent '+r.identifier+' rev '+revision,closingFence:null},
                    {title:'Decision',text:'Decision '+r.identifier+' rev '+revision,closingFence:null}]}))};
            if(nextText) {const wait=nextText;nextText=undefined;await wait;}
            return result;
        }
        assert.equal(method,'ddta/documentationComposition');
        if(failRdf) throw new Error('test RDF failure');
        const text=params.selection.paths.map(p=>'<urn:'+path.basename(p,'.md')+
            '> <urn:p> <urn:revision-'+revision+'> .\n').join('');
        const result={...capture,selection:{items:currentRows.map(r=>({...r,included:params.selection.paths.includes(r.projectPath)}))},turtle:incomplete?null:text,
            tripleCount:params.selection.paths.length,rdfComplete:!incomplete};
        if(nextComposition) {
            const wait=nextComposition;
            nextComposition=undefined;
            await wait;
        }
        return result;
    }};
    const load=Module._load;
    try {
        Module._load=(name,...args)=>name==='vscode'?vscode:load(name,...args);
        delete require.cache[require.resolve('../out/context_authoring.js')];
        delete require.cache[require.resolve('../out/context_text.js')];
        delete require.cache[require.resolve('../out/context_visualization.js')];
        delete require.cache[require.resolve('../out/visualization_panel.js')];
        const workspaceState={get:key=>stored.get(key),async update(key,value) {
            writes.push({key,value});
            if(nextStorage) {
                const wait=nextStorage;
                nextStorage=undefined;
                await wait;
            }
            if(failStorage) {
                failStorage=false;
                throw new Error('test storage failure');
            }
            if(value===undefined) stored.delete(key);
            else stored.set(key,JSON.parse(JSON.stringify(value)));
        }};
        require('../out/context_authoring.js').registerContextAuthoring({subscriptions,workspaceState,extensionUri:uri(pathToFileURL(path.resolve(__dirname,'..')).href)},service,root,watcher);
    } finally {Module._load=load;}
    const provider=providers.get('ddta-context');
    return {commands,settings,tree,shown,window,requests,stored,warnings,writes,executions,
        documentation:()=>providers.get('ddta-context-text').provideTextDocumentContent(),
        graph:()=>providers.get('ddta-visualization').provideTextDocumentContent(),
        graphPanel:()=>graphPanel, graphMessages, graphInput:value=>graphInput.fire(value), waitRendererDelivery,
        pickPreset(id){pickedPreset=id;},
        markdownPreview:()=>markdownPreview,
        failMarkdownPreview(){failMarkdownPreview=true;},
        pickSections(keys){pickedSections=keys;},
        chooseLayout(layout){preferredLayout=layout;configurationEvents.fire({affectsConfiguration:key=>key==='ddta.composedDocumentationLayout'});},
        failRdf(){failRdf=true;},
        blockNextText(){let release;nextText=new Promise(r=>release=r);return release;},
        text:()=>provider.provideTextDocumentContent(),
        select(p){const editor={document:source(p),viewColumn:1};window.activeTextEditor=editor;sourceEvents.fire(editor);},
        edit(broken=false){
            revision++;
            incomplete=broken;
            editEvents.fire({document:window.activeTextEditor.document,contentChanges:[{}]});
        },
        saved(){watchEvents.fire(source(dec).uri);},
        check(p,included){checkboxEvents.fire({items:[[rows.find(r=>r.projectPath===p),included?1:0]]});},
        delete(p){currentRows=currentRows.filter(r=>r.projectPath!==p);revision++;watchEvents.fire(source(p).uri);},
        blockNextStorage(){
            let release;
            nextStorage=new Promise(resolve=>{release=resolve;});
            return release;
        },
        failNextStorage(){failStorage=true;},
        blockNextComposition(){
            let release;
            nextComposition=new Promise(resolve=>{release=resolve;});
            return release;
        },
        dispose(){for(const item of subscriptions)item.dispose();}};
}

test('E01: activate, expose native tree, exact Turtle beside original without focus change',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        assert.equal(f.settings['ddta.contextAuthoringActive'],true);
        assert.equal(f.shown.length,1);
        assert.equal(f.shown[0].document.uri.scheme,'ddta-context');
        assert.equal(f.shown[0].options.preserveFocus,true);
        assert.match(f.text(),/DEC-002-SEC/);
        assert.match(f.text(),/DEC-001-SEC/);
        assert.match(f.text(),/FR-001/);
        const roots=f.tree.provider.getChildren();
        assert.deepEqual(roots.map(r=>r.projectPath),[mr]);
        const children=f.tree.provider.getChildren(roots[0]);
        assert.match(f.tree.provider.getTreeItem(children[0]).description,/current · included/);
        assert.equal(f.tree.provider.getTreeItem(children[0]).checkboxState,1);
        assert.equal(f.tree.provider.getTreeItem(children[1]).description,'included');
    } finally {f.dispose();}
});

test('E02: open original from tree, follow new anchor, keep single preview',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.openContextDocument')(other);
        await turn();
        assert.equal(f.shown.length,2);
        assert.equal(f.shown[1].document.uri.scheme,'file');
        assert.match(f.text(),/DEC-001-SEC/);
        assert.match(f.text(),/DEC-002-SEC/);
        assert.equal(f.tree.provider.getTreeItem(rows[2]).description,'current · included');
        assert.doesNotMatch(f.text(),/FR-001/);
        f.select(mr);
        await turn();
        assert.match(f.text(),/MR-001/);
        assert.doesNotMatch(f.text(),/FR-001/);
        assert.match(f.tree.provider.getTreeItem(rows[0]).description,/current · included/);
        assert.match(f.tree.message,/3 documents included/);
    } finally {f.dispose();}
});

test('E01: edit invalidates preview rather than silently displaying stale Turtle',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        f.edit();
        assert.match(f.text(),/^# DDTA: Sources changed/);
        const root=f.tree.provider.getChildren()[0];
        assert.equal(f.tree.provider.getTreeItem(root).checkboxState,1);
        await f.commands.get('ddta.openContextualAuthoring')();
        assert.match(f.text(),/DEC-002-SEC/);
    } finally {f.dispose();}
});

const countCompositions=f=>f.requests.filter(
    request=>request.method==='ddta/documentationComposition').length;

test('E01c: burst of edits and file events coalesces after last change',async t=>{
    t.mock.timers.enable({apis:['setTimeout']});
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        assert.equal(countCompositions(f),1);
        f.edit();
        assert.match(f.text(),/^# DDTA: Sources changed/);
        t.mock.timers.tick(1500);
        f.edit();
        t.mock.timers.tick(1999);
        assert.equal(countCompositions(f),1);
        f.saved();
        t.mock.timers.tick(1999);
        assert.equal(countCompositions(f),1);
        t.mock.timers.tick(1);
        await turn();
        assert.equal(countCompositions(f),2);
        assert.match(f.text(),/revision-3/);
        assert.equal(f.shown.length,1);
    } finally {f.dispose();}
});

test('E01c: configured delay, incomplete response, then automatic repair',async t=>{
    t.mock.timers.enable({apis:['setTimeout']});
    const f=fixture(500);
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        f.edit(true);
        assert.match(f.text(),/^# DDTA: Sources changed/);
        t.mock.timers.tick(499);
        assert.equal(countCompositions(f),1);
        t.mock.timers.tick(1);
        await turn();
        assert.equal(countCompositions(f),2);
        assert.match(f.text(),/^# DDTA: Selected RDF is incomplete/);
        f.edit(false);
        t.mock.timers.tick(500);
        await turn();
        assert.match(f.text(),/revision-3/);
        assert.equal(countCompositions(f),3);
    } finally {f.dispose();}
});

test('E01c: pending older composition cannot overwrite a refreshed buffer',async t=>{
    t.mock.timers.enable({apis:['setTimeout']});
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        const release=f.blockNextComposition();
        f.edit();
        t.mock.timers.tick(2000);
        await turn();
        assert.equal(countCompositions(f),2);
        f.edit();
        t.mock.timers.tick(2000);
        await turn();
        assert.match(f.text(),/revision-3/);
        release();
        await turn();
        assert.match(f.text(),/revision-3/);
    } finally {f.dispose();}
});

test('E01c: new anchor, manual refresh and disposal cancel pending delay',async t=>{
    t.mock.timers.enable({apis:['setTimeout']});
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        f.edit();
        f.select(other);
        await turn();
        assert.doesNotMatch(f.text(),/FR-001/);
        let before=countCompositions(f);
        t.mock.timers.tick(2000);
        await turn();
        assert.equal(countCompositions(f),before);
        f.edit();
        await f.commands.get('ddta.openContextualAuthoring')();
        before=countCompositions(f);
        t.mock.timers.tick(2000);
        await turn();
        assert.equal(countCompositions(f),before);
        f.edit();
        f.dispose();
        t.mock.timers.tick(2000);
        await turn();
        assert.equal(countCompositions(f),before);
    } finally {f.dispose();}
});

test('E01c: automatic refresh does not reopen a dismissed preview',async t=>{
    t.mock.timers.enable({apis:['setTimeout']});
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        f.window.visibleTextEditors=[];
        f.edit();
        t.mock.timers.tick(2000);
        await turn();
        assert.match(f.text(),/revision-2/);
        assert.equal(f.shown.length,1);
        await f.commands.get('ddta.openContextualAuthoring')();
        assert.equal(f.shown.length,2);
    } finally {f.dispose();}
});

const pathsOfLastComposition=f=>f.requests.filter(
    request=>request.method==='ddta/documentationComposition').at(-1).params.selection.paths;
const checkState=(f,p)=>f.tree.provider.getTreeItem(rows.find(r=>r.projectPath===p)).checkboxState;

test('E2: node toggle is independent of branch and original editor focus',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        f.check(dec,false);
        await turn();
        assert.deepEqual(new Set(pathsOfLastComposition(f)),new Set([mr,other,fr]));
        assert.equal(checkState(f,dec),0);
        assert.equal(checkState(f,fr),1);
        assert.match(f.tree.provider.getTreeItem(rows[1]).description,/branch 1\/2/);
        assert.equal(f.window.activeTextEditor.document.uri.toString(),source(dec).uri.toString());
        assert.match(f.tree.message,/manual/);
        f.check(dec,true);
        await turn();
        assert.equal(checkState(f,dec),1);
    } finally {f.dispose();}
});

test('E2: branch inclusion/exclusion delegates to native selection and merges exact paths',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.excludeContextBranch')(rows[1]);
        assert.deepEqual(new Set(pathsOfLastComposition(f)),new Set([mr,other]));
        assert.equal(checkState(f,fr),0);
        await f.commands.get('ddta.includeContextBranch')(rows[1]);
        assert.deepEqual(new Set(pathsOfLastComposition(f)),new Set([mr,dec,other,fr]));
        const branchCalls=f.requests.filter(r=>r.method==='ddta/documentationSelection');
        assert.equal(branchCalls.length,2);
        for(const call of branchCalls) assert.deepEqual(call.params.selection.branches,[dec]);
    } finally {f.dispose();}
});

test('E2: clear, select all, reset and navigation distinguish manual and default',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.clearContextSelection')();
        assert.deepEqual(pathsOfLastComposition(f),[]);
        assert.equal(f.text(),'');
        assert.match(f.tree.message,/0 documents included.*manual/);
        await f.commands.get('ddta.selectAllContextDocuments')();
        assert.equal(pathsOfLastComposition(f).length,4);
        await f.commands.get('ddta.resetContextSelection')();
        assert.match(f.tree.message,/default/);
        f.check(fr,false);
        await turn();
        assert.match(f.tree.message,/manual/);
        f.select(mr);
        await turn();
        assert.match(f.tree.message,/default/);
        assert.deepEqual(new Set(pathsOfLastComposition(f)),new Set([mr,dec,other]));
    } finally {f.dispose();}
});

test('E2: manual intent survives rapid checkbox actions, buffer edits and manual refresh',async t=>{
    t.mock.timers.enable({apis:['setTimeout']});
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        f.check(fr,false);
        f.check(other,false);
        await turn();
        assert.deepEqual(new Set(pathsOfLastComposition(f)),new Set([mr,dec]));
        f.edit();
        assert.equal(checkState(f,fr),0);
        assert.equal(checkState(f,dec),1);
        t.mock.timers.tick(2000);
        await turn();
        assert.deepEqual(new Set(pathsOfLastComposition(f)),new Set([mr,dec]));
        await f.commands.get('ddta.openContextualAuthoring')();
        assert.deepEqual(new Set(pathsOfLastComposition(f)),new Set([mr,dec]));
    } finally {f.dispose();}
});

test('E2: selection change rejects an older pending composition',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        const release=f.blockNextComposition();
        f.check(fr,false);
        await turn();
        f.check(other,false);
        await turn();
        assert.deepEqual(new Set(pathsOfLastComposition(f)),new Set([mr,dec]));
        const text=f.text();
        release();
        await turn();
        assert.equal(f.text(),text);
        assert.equal(checkState(f,fr),0);
        assert.equal(checkState(f,other),0);
    } finally {f.dispose();}
});

test('E2: removed selected file is reported and pruned after refresh',async t=>{
    t.mock.timers.enable({apis:['setTimeout']});
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.selectAllContextDocuments')();
        f.delete(fr);
        t.mock.timers.tick(2000);
        await turn();
        assert.deepEqual(new Set(pathsOfLastComposition(f)),new Set([mr,dec,other]));
        assert.match(f.tree.message,/removed paths: FR\/FR-001.md/);
        assert.doesNotMatch(f.text(),/FR-001/);
    } finally {f.dispose();}
});

test('E3: pin freezes exact default paths, not editor focus or anchor',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.pinContextSelection')();
        assert.equal(f.settings['ddta.contextPinned'],true);
        assert.equal(f.tree.description,'Pinned');
        assert.equal(f.requests.filter(r=>r.method==='ddta/documentationViewContext').at(-1).params.anchorPath,null);
        assert.deepEqual(f.stored.get(storageKey),{contractVersion:1,paths:[dec,other,fr,mr].sort()});
        const before=countCompositions(f),text=f.text();
        await f.commands.get('ddta.openContextDocument')(other);
        await turn();
        assert.equal(countCompositions(f),before);
        assert.equal(f.text(),text);
        assert.match(f.tree.provider.getTreeItem(rows[2]).description,/current/);
        assert.doesNotMatch(f.tree.provider.getTreeItem(rows[1]).description,/current/);
        await f.commands.get('ddta.unpinContextSelection')();
        assert.equal(f.settings['ddta.contextPinned'],false);
        assert.equal(f.stored.has(storageKey),false);
        assert.deepEqual(new Set(pathsOfLastComposition(f)),new Set([mr,dec,other]));
        assert.match(f.tree.message,/default/);
    } finally {f.dispose();}
});

test('E3: pinned checkbox and branch edits persist; reset unpins from preview focus',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        f.check(other,false);
        await turn();
        await f.commands.get('ddta.pinContextSelection')();
        await f.commands.get('ddta.excludeContextBranch')(rows[1]);
        assert.deepEqual(f.stored.get(storageKey).paths,[mr]);
        await f.commands.get('ddta.includeContextBranch')(rows[1]);
        assert.deepEqual(f.stored.get(storageKey).paths,[dec,fr,mr].sort());
        f.select(other);
        f.window.activeTextEditor=f.window.visibleTextEditors.find(e=>e.document.uri.scheme==='ddta-context');
        await f.commands.get('ddta.resetContextSelection')();
        assert.equal(f.tree.description,'Follow active document');
        assert.equal(f.stored.has(storageKey),false);
        assert.deepEqual(new Set(pathsOfLastComposition(f)),new Set([mr,dec,other]));
    } finally {f.dispose();}
});

test('E3: pinned editing retains debounce across navigation and RDF repair',async t=>{
    t.mock.timers.enable({apis:['setTimeout']});
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.pinContextSelection')();
        const saved=f.stored.get(storageKey),writes=f.writes.length;
        f.edit(true);
        f.select(other);
        t.mock.timers.tick(2000);
        await turn();
        assert.match(f.text(),/Selected RDF is incomplete/);
        assert.deepEqual(f.stored.get(storageKey),saved);
        f.edit();
        t.mock.timers.tick(2000);
        await turn();
        assert.match(f.text(),/revision-3/);
        assert.match(f.text(),/FR-001/);
        assert.equal(f.writes.length,writes);
    } finally {f.dispose();}
});

test('E3: restore from workspace state, prune missing paths without requiring prior anchor',async()=>{
    const stored=new Map();
    const first=fixture(undefined,stored);
    try {
        await first.commands.get('ddta.openContextualAuthoring')();
        await first.commands.get('ddta.pinContextSelection')();
    } finally {first.dispose();}
    const next=fixture(undefined,stored,rows.filter(r=>r.projectPath!==dec&&r.projectPath!==fr));
    try {
        next.select(other);
        await next.commands.get('ddta.openContextualAuthoring')();
        assert.equal(next.tree.description,'Pinned');
        assert.deepEqual(next.stored.get(storageKey).paths,[other,mr].sort());
        assert.match(next.tree.message,/removed paths: DEC\/DEC-001-SEC.md, FR\/FR-001.md/);
        assert.equal(next.requests.filter(r=>r.method==='ddta/documentationViewContext').every(r=>r.params.anchorPath===null),true);
        assert.deepEqual(new Set(pathsOfLastComposition(next)),new Set([mr,other]));
    } finally {next.dispose();}
});

test('E3: persist empty selection and restore it even with no source editor',async()=>{
    const stored=new Map();
    const first=fixture(undefined,stored);
    try {
        await first.commands.get('ddta.openContextualAuthoring')();
        await first.commands.get('ddta.clearContextSelection')();
        await first.commands.get('ddta.pinContextSelection')();
        assert.deepEqual(stored.get(storageKey).paths,[]);
    } finally {first.dispose();}
    const next=fixture(undefined,stored);
    try {
        next.window.activeTextEditor=undefined;
        await next.commands.get('ddta.openContextualAuthoring')();
        assert.equal(next.tree.description,'Pinned');
        assert.deepEqual(pathsOfLastComposition(next),[]);
        await next.commands.get('ddta.unpinContextSelection')();
        assert.equal(next.stored.has(storageKey),false);
        assert.match(next.text(),/Open a document/);
    } finally {next.dispose();}
});

test('E3: reject incompatible or unsafe saved records, isolate other project keys',async()=>{
    for(const bad of [{contractVersion:2,paths:[mr]},{contractVersion:1,paths:['../other.md']},
        {contractVersion:1,paths:[mr],turtle:'cached'}]) {
        const f=fixture(undefined,new Map([[storageKey,bad],['ddta.contextPin:other',{contractVersion:1,paths:[]}]]));
        try {
            await f.commands.get('ddta.openContextualAuthoring')();
            assert.equal(f.tree.description,'Follow active document');
            assert.match(f.warnings[0],/incompatible saved context pin/);
            assert.equal(f.writes.length,0);
            await f.commands.get('ddta.pinContextSelection')();
            assert.deepEqual(f.stored.get('ddta.contextPin:other'),{contractVersion:1,paths:[]});
        } finally {f.dispose();}
    }
});

test('E3: unpin supersedes delayed pinned selection and cannot restore stale persistence',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.pinContextSelection')();
        const release=f.blockNextComposition();
        f.check(fr,false);
        await turn();
        f.select(other);
        await f.commands.get('ddta.unpinContextSelection')();
        const text=f.text();
        release();
        await turn();
        assert.equal(f.stored.has(storageKey),false);
        assert.equal(f.text(),text);
        assert.match(f.tree.message,/default/);
    } finally {f.dispose();}
});

test('E3: persisted writes cannot finish out of order across rapid unpin',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        const release=f.blockNextStorage();
        const pin=f.commands.get('ddta.pinContextSelection')();
        await turn();
        assert.equal(f.writes.length,1);
        const unpin=f.commands.get('ddta.unpinContextSelection')();
        await turn();
        assert.equal(f.writes.length,1);
        assert.equal(f.tree.description,'Follow active document');
        release();
        await Promise.all([pin,unpin]);
        assert.equal(f.writes.length,2);
        assert.equal(f.stored.has(storageKey),false);
    } finally {f.dispose();}
});

test('E3: persistence failure notifies and leaves operative selection intact',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        f.failNextStorage();
        await f.commands.get('ddta.pinContextSelection')();
        assert.match(f.warnings[0],/context pin persistence failed/);
        assert.equal(f.stored.has(storageKey),false);
        assert.equal(f.tree.description,'Pinned');
        assert.match(f.text(),/FR-001/);
        await f.commands.get('ddta.openContextualAuthoring')();
        assert.equal(f.stored.has(storageKey),true);
    } finally {f.dispose();}
});

test('E4: use a single document selection; section filter is view-local',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.openComposedDocumentation')();
        assert.match(f.documentation(),/Decision FR-001/);
        assert.ok(f.executions.some(e=>e.id==='markdown.showLockedPreviewToSide'));
        const before=f.requests.length, turtle=f.text();
        f.pickSections(['section:Intent']);
        await f.commands.get('ddta.filterComposedSections')();
        assert.match(f.documentation(),/Intent FR-001/);
        assert.doesNotMatch(f.documentation(),/Decision FR-001/);
        assert.equal(f.requests.length,before);
        assert.equal(f.text(),turtle);
        assert.equal(checkState(f,fr),1);
        f.check(fr,false);
        await turn();
        assert.doesNotMatch(f.documentation(),/FR-001/);
        assert.match(f.documentation(),/Intent MR-001/);
        assert.doesNotMatch(f.documentation(),/Decision MR-001/);
        await f.commands.get('ddta.resetComposedSections')();
        assert.match(f.documentation(),/Decision MR-001/);
    } finally {f.dispose();}
});

test('E4: pinned text follows edits even with incomplete RDF and no filter changes',async t=>{
    t.mock.timers.enable({apis:['setTimeout']});
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.pinContextSelection')();
        await f.commands.get('ddta.openComposedDocumentation')();
        f.select(other);
        f.edit(true);
        assert.match(f.documentation(),/Sources changed/);
        t.mock.timers.tick(2000);
        await turn();
        assert.match(f.text(),/Selected RDF is incomplete/);
        assert.match(f.documentation(),/Intent FR-001 rev 2/);
    } finally {f.dispose();}
});

test('E4: old text result cannot overwrite a later document selection',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        const release=f.blockNextText();
        const open=f.commands.get('ddta.openComposedDocumentation')();
        await turn();
        f.check(fr,false);
        await turn();
        const expected=f.documentation();
        assert.doesNotMatch(expected,/FR-001/);
        release();
        await open;
        assert.equal(f.documentation(),expected);
    } finally {f.dispose();}
});

test('E4: native RDF request failure does not suppress current composed text',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.openComposedDocumentation')();
        f.failRdf();
        f.check(fr,false);
        await turn();
        assert.match(f.text(),/Contextual Turtle unavailable/);
        assert.match(f.documentation(),/Decision MR-001/);
        assert.doesNotMatch(f.documentation(),/FR-001/);
    } finally {f.dispose();}
});

test('E4: native preview remains bound to virtual Markdown during source navigation',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.openComposedDocumentation')();
        const resource=f.markdownPreview().resource.toString();
        assert.equal(resource,'ddta-context-text:/Documentation.md');
        assert.equal(f.markdownPreview().locked,true);
        assert.match(f.documentation(),/Decision FR-001/);
        // Follow changes the composed selection but not the preview URI.
        await f.commands.get('ddta.openContextDocument')(other);
        await turn();
        assert.equal(f.markdownPreview().resource.toString(),resource);
        assert.doesNotMatch(f.documentation(),/Decision FR-001/);
        assert.match(f.documentation(),/Decision MR-001/);
        // DDTA Pin is independent of the renderer lock.
        await f.commands.get('ddta.pinContextSelection')();
        f.select(dec);
        await turn();
        assert.equal(f.markdownPreview().resource.toString(),resource);
        assert.doesNotMatch(f.documentation(),/Decision FR-001/);
        f.check(fr,true);
        await turn();
        assert.match(f.documentation(),/Decision FR-001/);
        assert.equal(f.markdownPreview().resource.toString(),resource);
    } finally {f.dispose();}
});

test('E4: unavailable locked preview falls back to virtual Markdown, never unlocked preview',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        f.failMarkdownPreview();
        await f.commands.get('ddta.openComposedDocumentation')();
        assert.ok(f.shown.some(entry=>entry.document.uri.scheme==='ddta-context-text'&&
            entry.options.preserveFocus===true));
        assert.equal(f.executions.some(e=>e.id==='markdown.showPreviewToSide'),false);
        assert.match(f.documentation(),/Decision MR-001/);
    } finally {f.dispose();}
});

test('E4: compact layout retains text and source links; switching layout is presentation-only',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.openComposedDocumentation')();
        assert.match(f.documentation(),/^### \[MR-001 — Synthetic\]\(<\/MR\/MR-001\.md>\)/m);
        assert.match(f.documentation(),/^\*\*Intent\*\*$/m);
        assert.doesNotMatch(f.documentation(),/^## Intent$/m);
        assert.match(f.documentation(),/Intent MR-001 rev 1/);
        assert.match(f.documentation(),/^---$/m);
        assert.doesNotMatch(f.documentation(),/\[Source:/);
        f.pickSections(['section:Intent']);
        await f.commands.get('ddta.filterComposedSections')();
        const before=f.requests.length, turtle=f.text(), compact=f.documentation();
        await f.commands.get('ddta.toggleComposedDocumentationLayout')();
        assert.match(f.documentation(),/^# MR-001 — Synthetic$/m);
        assert.match(f.documentation(),/^## Intent$/m);
        assert.match(f.documentation(),/\[Source: MR\/MR-001\\\.md\]\(<\/MR\/MR-001\.md>\)/);
        assert.doesNotMatch(f.documentation(),/Decision MR-001/);
        assert.equal(f.requests.length,before);
        assert.equal(f.text(),turtle);
        assert.equal(checkState(f,mr),1);
        await f.commands.get('ddta.toggleComposedDocumentationLayout')();
        assert.equal(f.documentation(),compact);
    } finally {f.dispose();}
});

test('E4: configured preferred layout and live changes preserve selection and preview lock',async()=>{
    const f=fixture(undefined,new Map(),rows,'standard');
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        await f.commands.get('ddta.openComposedDocumentation')();
        assert.match(f.documentation(),/^## Decision$/m);
        const before=f.requests.length, target=f.markdownPreview().resource.toString();
        f.chooseLayout('compact');
        assert.match(f.documentation(),/^\*\*Decision\*\*$/m);
        assert.equal(f.requests.length,before);
        assert.equal(f.markdownPreview().resource.toString(),target);
        f.check(fr,false);
        await turn();
        assert.doesNotMatch(f.documentation(),/FR-001/);
        assert.match(f.documentation(),/^\*\*Decision\*\*$/m);
    } finally {f.dispose();}
});


test('E4: workspace-root links preserve encoded path segments and reject unsafe targets',()=>{
    const f=fixture();
    try {
        const {renderText}=require('../out/context_text.js');
        const observed={...rows[0],projectPath:'MR/MR #(x).md',uri:'file:///C:/Users/Test%20Name/MR/MR%20%23%28x%29.md',sections:[]};
        const capture={...header,documents:[observed]};
        for(const layout of ['compact','standard']) {
            const markdown=renderText(capture,null,layout);
            assert.ok(markdown.includes('(</MR/MR%20%23%28x%29.md>)'));
            assert.doesNotMatch(markdown,/(?:file|vscode):\/\//);
        }
        for(const uri of ['command:ddta.analyze','https://example.invalid/x','file:///C:/a.md#fragment','not a URI']) {
            const markdown=renderText({...capture,documents:[{...observed,uri}]},null);
            assert.match(markdown,/^### MR-001 — Synthetic$/m);
            assert.doesNotMatch(markdown,/\]\(/);
        }
        for(const projectPath of ['../MR.md','/MR.md','MR/../MR.md','MR//MR.md','C:/MR.md','MR\\MR.md']) {
            const markdown=renderText({...capture,documents:[{...observed,projectPath}]},null);
            assert.match(markdown,/^### MR-001 — Synthetic$/m);
            assert.doesNotMatch(markdown,/\]\(/);
        }
    } finally {f.dispose();}
});

test('VIS-INT02: same published Turtle, direct integrated tab, independent settings',async()=>{
    const f=fixture();
    try {
        await f.commands.get('ddta.openContextualAuthoring')();
        assert.equal(f.requests.filter(r=>r.method==='ddta/visualize').length,0);
        await f.commands.get('ddta.openContextVisualization')(); await turn();
        assert.ok(f.graphPanel());
        assert.match(f.graphPanel().webview.html,/sandbox="allow-scripts"/);
        assert.equal(f.markdownPreview(),null);
        f.graphInput({kind:'ready'}); await turn();
        assert.equal(f.graphMessages.find(m=>m.kind==='view').view.active,'complete');
        // The opaque frame must not need VS Code's local-resource service worker.
        assert.doesNotMatch(f.graphPanel().webview.html,/src=.{0,400}renderer\.js/);
        const assets=await f.waitRendererDelivery();
        assert.equal(assets.kind,'rendererAssets',assets.error||'Installed renderer bundle not delivered');
        assert.ok(assets.script.length>10000,'Incomplete renderer bundle');
        assert.match(assets.style,/#canvas/);
        assert.equal(f.requests.filter(r=>r.method==='ddta/visualize').at(-1).params.source.content,f.text());
        const count=f.requests.filter(r=>r.method==='ddta/documentationComposition').length;
        f.graphInput({kind:'action',action:{kind:'select',id:'functional'}});
        await new Promise(resolve=>setTimeout(resolve,180));
        assert.equal(f.requests.filter(r=>r.method==='ddta/documentationComposition').length,count);
        assert.match(f.graph(),/Functional/);
        f.graphInput({kind:'action',action:{kind:'term',tab:'functional',field:'classes',iri:vizIri('Function'),checked:false}});
        await new Promise(resolve=>setTimeout(resolve,180));
        assert.ok(f.requests.filter(r=>r.method==='ddta/visualize').at(-1).params.configuration.view.classes.exclude.includes(vizIri('Function')));
        f.check(other,false); await turn(); await turn();
        assert.equal(f.requests.filter(r=>r.method==='ddta/visualize').at(-1).params.source.content,f.text());
        assert.doesNotMatch(f.graph(),/DEC-002-SEC/);
        await f.commands.get('ddta.openVisualizationReference')();
        assert.equal(f.markdownPreview().resource.scheme,'ddta-visualization');
        assert.equal(f.markdownPreview().locked,true);
        f.edit(true); assert.doesNotMatch(f.graph(),/```mermaid/);
        assert.equal(f.stored.get('ddta.visualizationViews:'+root).active,'functional');
    } finally {f.dispose();}
});
