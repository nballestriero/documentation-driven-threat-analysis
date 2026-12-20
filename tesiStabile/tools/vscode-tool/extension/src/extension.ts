/** DDTA transport and commands. Semantic services remain in Python. VS-ARCH-02. */
import * as vscode from 'vscode';
import * as path from 'path';
import * as fs from 'fs';
import { LanguageClient, LanguageClientOptions, ServerOptions } from 'vscode-languageclient/node';
import { registerDocumentationCommands } from './documentation_commands';
import { registerViewCommands } from './view_commands';
import { registerContextAuthoring } from './context_authoring';

let client: LanguageClient | undefined;

interface CompletionTrace {
    uri: string;
    position: {line: number; character: number};
    externalCount: number;
    corroborated: number;
    externalNotMatchedByIri: number;
}
interface SyntaxStatus {
    externalStatus: string;
    regions: {sourceVersion: number; current: boolean; syntaxCount: number}[];
}
interface Health {
    project: string;
    documents: number;
    parseComplete: boolean;
    externalStatus: string;
    externalVersion: string | null;
    lastCompletion: CompletionTrace | null;
}

/** Wait for observable editor state; never interpret an absent response as PASS. */
async function waitFor(predicate: () => boolean | Promise<boolean>, message: string): Promise<void> {
    for (let attempt = 0; attempt < 100; attempt++) {
        if (await predicate()) return;
        await new Promise(resolve => setTimeout(resolve, 200));
    }
    throw new Error(message);
}

/** Edit a disposable fixture in memory; no save or file replacement is performed. */
async function setBuffer(document: vscode.TextDocument, text: string): Promise<void> {
    if (document.getText() === text) return;
    const edit = new vscode.WorkspaceEdit();
    edit.replace(document.uri, new vscode.Range(document.positionAt(0),
        document.positionAt(document.getText().length)), text);
    if (!await vscode.workspace.applyEdit(edit)) throw new Error('Cannot edit disposable fixture.');
}

/** VS-EXT-01/04, VS-MD-02/04, VS-RC-01: actual providers in a disposable project.
 * Restore the original buffers in finally blocks. Test both membership and
 * exclusion, not only the presence of a valid candidate.
 */
async function checkSession(service: LanguageClient, root: string,
                            log: vscode.OutputChannel): Promise<void> {
    const health = () => service.sendRequest<Health>('ddta/health', {});
    const initial = await health();
    log.appendLine(`Health: ${JSON.stringify(initial)}`);
    if (initial.project !== 'measurement-demo' || !initial.parseComplete ||
            initial.externalStatus !== 'ready' || initial.externalVersion !== '0.24.0') {
        throw new Error('Probe requires unmodified mixed fixture and standalone Turtle server 0.24.0.');
    }
    const turtle = await vscode.workspace.openTextDocument(path.join(root, 'model', 'functions.ttl'));
    const markdown = await vscode.workspace.openTextDocument(path.join(root, 'model', 'authoring.md'));
    const syntaxProbe = await vscode.workspace.openTextDocument(path.join(root, 'model', 'syntax-probe.ttl'));
    if (turtle.languageId !== 'turtle' || markdown.languageId !== 'markdown') {
        throw new Error(`Unexpected languages: ${turtle.languageId}, ${markdown.languageId}`);
    }
    const names = ['hasFunctionType', 'hasInputContract', 'hasOutputContract', 'hasSubFunction', 'mustPrecede'];
    const expected = new Set(names.map(name => `d:${name}`));
    const labelOf = (item: vscode.CompletionItem): string =>
        typeof item.label === 'string' ? item.label : item.label.label;
    const completion = async (document: vscode.TextDocument, at: vscode.Position): Promise<vscode.CompletionItem[]> => {
        const result = await vscode.commands.executeCommand<vscode.CompletionList>(
            'vscode.executeCompletionItemProvider', document.uri, at);
        return result?.items ?? [];
    };
    for (const document of [turtle, markdown]) {
        const text = document.getText();
        const start = text.indexOf('d:hasOutputContract');
        if (start < 0) throw new Error('Missing fixture property');
        const at = document.positionAt(start + 2);
        const items = await completion(document, at);
        const labels = items.map(labelOf);
        log.appendLine(`Completion ${document.languageId}: ${JSON.stringify(labels)}`);
        if (labels.length !== expected.size || !labels.every(label => expected.has(label)) ||
                new Set(labels).size !== expected.size || !items.every(item =>
                    item.detail === `https://w3id.org/ddta/core#${labelOf(item).slice(2)}`)) {
            throw new Error(`Unexpected or missing completion candidates in ${document.languageId}`);
        }
        const trace = (await health()).lastCompletion;
        if (!trace || vscode.Uri.parse(trace.uri).fsPath !== document.uri.fsPath ||
                trace.position.line !== at.line || trace.position.character !== at.character ||
                trace.externalCount < 1 || trace.corroborated < 1) {
            throw new Error(`External completion contribution not observed in ${document.languageId}`);
        }
        log.appendLine(`PASS exact semantic completions (${document.languageId}): ${JSON.stringify(trace)}`);
        for (const item of items) {
            const range = item.range instanceof vscode.Range ? item.range : item.range?.replacing;
            if (!range || document.getText(range) !== 'd:hasOutputContract') {
                throw new Error(`Incorrect source edit interval in ${document.languageId}`);
            }
        }
        const classStart = text.indexOf('a d:Function', document === markdown ? text.indexOf('ex:MarkdownProbe a') : 0);
        if (classStart < 0) throw new Error('Missing fixture class');
        const classes = await completion(document, document.positionAt(classStart + 'a d:Function'.length));
        if (!classes.some(item => labelOf(item) === 'd:Function' &&
                item.detail === 'https://w3id.org/ddta/core#Function')) {
            throw new Error(`Class completion missing in ${document.languageId}`);
        }
        const objectStart = text.indexOf('ex:Output', start);
        if (objectStart < 0) throw new Error('Missing fixture object');
        const objects = await completion(document, document.positionAt(objectStart + 3));
        for (const name of ['Output', 'MarkdownOutput']) {
            if (!objects.some(item => labelOf(item) === `ex:${name}` && item.detail === `urn:demo:${name}`)) {
                throw new Error(`Cross-format object ${name} missing in ${document.languageId}`);
            }
        }
        const hovers = await vscode.commands.executeCommand<vscode.Hover[]>(
            'vscode.executeHoverProvider', document.uri, document.positionAt(start + 4));
        if (!(hovers ?? []).some(hover => hover.contents.some(content =>
                (typeof content === 'string' ? content : content.value).includes('contratto')))) {
            throw new Error(`DDTA hover missing in ${document.languageId}`);
        }
        log.appendLine(`PASS edit ranges, class, cross-format objects and hover (${document.languageId})`);
    }
    const prose = await completion(markdown, new vscode.Position(0, 3));
    if (prose.some(item => item.detail?.startsWith('https://w3id.org/ddta/') || item.detail?.startsWith('urn:demo:'))) {
        throw new Error('DDTA suggestions leaked into Markdown prose');
    }
    log.appendLine('PASS no DDTA completion in Markdown prose');

    const checkSyntax = async (document: vscode.TextDocument, invalid: string,
                               firstLine: number, lastLine: number): Promise<void> => {
        const original = document.getText();
        const disk = fs.readFileSync(document.uri.fsPath);
        const syntax = () => vscode.languages.getDiagnostics(document.uri).filter(entry =>
            entry.source === 'turtle' && entry.code === 'syntax' &&
            entry.severity === vscode.DiagnosticSeverity.Error);
        const fallback = () => vscode.languages.getDiagnostics(document.uri).some(entry => entry.code === 'DDTA-PARSE');
        const reported = async (errors: boolean): Promise<boolean> => {
            const status = await service.sendRequest<SyntaxStatus>('ddta/syntaxStatus', {uri: document.uri.toString()});
            const first = status.regions[0];
            return status.externalStatus === 'ready' && !!first && first.current &&
                first.sourceVersion === document.version && (first.syntaxCount > 0) === errors;
        };
        if (invalid === original) throw new Error('Syntax probe did not change the fixture');
        try {
            await setBuffer(document, invalid);
            await waitFor(async () => syntax().length > 0 && !fallback() && await reported(true),
                `No mapped external syntax error in ${document.languageId}`);
            if (syntax().some(entry => entry.range.start.line < firstLine || entry.range.start.line > lastLine)) {
                throw new Error(`Syntax diagnostic outside Turtle source region (${document.languageId})`);
            }
            const state = await health();
            if (state.parseComplete) throw new Error('Internal RDF parsing did not mark the invalid snapshot incomplete');
            if (!document.isDirty || !disk.equals(fs.readFileSync(document.uri.fsPath))) {
                throw new Error('Syntax test must remain an unsaved edit');
            }
            log.appendLine(`PASS external syntax and internal incomplete state (${document.languageId})`);
        } finally {
            await setBuffer(document, original);
        }
        await waitFor(async () => syntax().length === 0 && !fallback() && await reported(false) && (await health()).parseComplete,
            `Syntax recovery failed (${document.languageId})`);
        if (!disk.equals(fs.readFileSync(document.uri.fsPath))) throw new Error('Probe changed disk source');
        log.appendLine(`PASS syntax recovery without saving (${document.languageId})`);
    };
    await checkSyntax(syntaxProbe, syntaxProbe.getText().replace(/\.(\s*)$/, '$1'), 0, syntaxProbe.lineCount - 1);
    const mdText = markdown.getText();
    const mdStart = markdown.positionAt(mdText.indexOf('@prefix d:')).line;
    const mdEnd = markdown.positionAt(mdText.indexOf('d:maxOccurs 1 .')).line;
    await checkSyntax(markdown, mdText.replace('d:maxOccurs 1 .', 'd:maxOccurs 1'), mdStart, mdEnd);

    const report = await service.sendRequest<string>('ddta/analyze', {});
    const reportPath = vscode.Uri.parse(report).fsPath;
    const jsonPath = path.join(path.dirname(reportPath), 'report.json');
    if (!fs.existsSync(reportPath) || !fs.existsSync(jsonPath)) throw new Error('Missing report files');
    const data = JSON.parse(fs.readFileSync(jsonPath, 'utf8'));
    const contracts = data.engines.find((engine: {id: string}) => engine.id === 'contracts');
    if (contracts?.status !== 'completed' || !contracts.result.functions.some(
            (f: {function: string; diagnostics: {code: string}[]}) => f.function === 'urn:demo:Measure' &&
            f.diagnostics.some(d => d.code === 'DDTA-RC-NO-SEMANTIC-OVERLAP'))) {
        throw new Error('Expected Contracts comparison not found in mixed-source report');
    }
    await waitFor(() => vscode.languages.getDiagnostics().some(([uri, entries]) =>
        uri.fsPath.toLowerCase().startsWith(root.toLowerCase() + path.sep) &&
        entries.some(entry => entry.code === 'DDTA-RC-NO-SEMANTIC-OVERLAP' && entry.source === 'DDTA contracts')),
        'Contracts diagnostic not published');
    log.appendLine(`PASS mixed-source Contracts report and diagnostic: ${report}`);
    // VS-LOC-03/05: inspect the actual editor diagnostic range, not just its code.
    const original = markdown.getText();
    const disk = fs.readFileSync(markdown.uri.fsPath);
    const invalid = original.replace('d:hasContentType ex:Pressure', 'd:hasContentType ex:Temperature')
        .replace('d:maxOccurs 1 .', 'd:maxOccurs ex:Pressure .');
    const invalidStructure = () => vscode.languages.getDiagnostics(markdown.uri).filter(entry =>
        entry.code === 'DDTA-RC-INVALID-STRUCTURE' && entry.source === 'DDTA contracts');
    const atExpectedObject = (): boolean => {
        const text = markdown.getText();
        const last = text.indexOf('ex:Pressure', text.indexOf('d:maxOccurs'));
        return last >= 0 && invalidStructure().length === 1 && invalidStructure().every(entry =>
            entry.range.start.isEqual(markdown.positionAt(last)) &&
            markdown.getText(entry.range) === 'ex:Pressure');
    };
    try {
        await setBuffer(markdown, invalid);
        await waitFor(atExpectedObject, 'Invalid cardinality not localized in Markdown');
        log.appendLine('PASS semantic range: maxOccurs object in Markdown');
        const moved = invalid.replace('    d:maxOccurs ex:Pressure', '        d:maxOccurs\n            ex:Pressure');
        await setBuffer(markdown, moved);
        await waitFor(atExpectedObject, 'Semantic range did not follow whitespace edit');
        if (!markdown.isDirty || !disk.equals(fs.readFileSync(markdown.uri.fsPath))) {
            throw new Error('Semantic location test changed the saved document');
        }
        log.appendLine('PASS semantic range follows spaces and newline without saving');
        await setBuffer(markdown, moved.replace('ex:Pressure .', '1 .'));
        const correctedReport = await service.sendRequest<string>('ddta/analyze', {});
        const corrected = JSON.parse(fs.readFileSync(path.join(path.dirname(vscode.Uri.parse(correctedReport).fsPath), 'report.json'), 'utf8'));
        const correctedEngine = corrected.engines.find((engine: {id: string}) => engine.id === 'contracts');
        if (correctedEngine?.status !== 'completed' || !correctedEngine.result.functions.some(
            (f: {function: string; diagnostics: unknown[]}) => f.function === 'urn:demo:Measure' && f.diagnostics.length === 0)) {
            throw new Error('Corrected semantic analysis was not verified');
        }
        await waitFor(async () => invalidStructure().length === 0 && (await health()).parseComplete,
            'Corrected cardinality did not clear');
        log.appendLine('PASS semantic range cleared on correction');
    } finally {
        await setBuffer(markdown, original);
    }
    if (!disk.equals(fs.readFileSync(markdown.uri.fsPath))) throw new Error('Probe changed saved document');
    await waitFor(() => vscode.languages.getDiagnostics(markdown.uri).some(entry =>
        entry.code === 'DDTA-RC-NO-SEMANTIC-OVERLAP' && markdown.getText(entry.range) === 'ex:Pressure'),
        'Original localized comparison not restored');
    log.appendLine('PASS semantic localization restored original fixture');
    await vscode.window.showTextDocument(markdown, {preview: false});
    log.appendLine('PASS: DDTA external LSP and Markdown editor checks');
}

/** Start one local server for the selected project, with explicit source paths. */
export async function activate(context: vscode.ExtensionContext): Promise<void> {
    const log = vscode.window.createOutputChannel('DDTA Language Server');
    context.subscriptions.push(log);
    log.appendLine('DDTA activation started');
    const folders = vscode.workspace.workspaceFolders;
    if (!vscode.workspace.isTrusted || folders?.length !== 1) {
        log.appendLine('FAIL: one trusted workspace required');
        void vscode.window.showWarningMessage('DDTA requires one trusted project folder.');
        return;
    }
    const root = folders[0].uri.fsPath;
    if (!fs.existsSync(path.join(root, 'ddta-project.yaml'))) {
        log.appendLine('FAIL: ddta-project.yaml not found');
        return;
    }
    const config = vscode.workspace.getConfiguration('ddta');
    const output = config.get<string>('reportRoot', '');
    if (!output) {
        log.appendLine('FAIL: missing report configuration');
        void vscode.window.showErrorMessage('DDTA: configure ddta.reportRoot.');
        return;
    }
    // VS-EXT-03: no concurrent Turtle extension in the DDTA test profile.
    const dependencyFile = path.resolve(context.extensionPath, '..', 'editor-dependencies.json');
    const dependency = JSON.parse(fs.readFileSync(dependencyFile, 'utf8')).languageServers[0];
    if (vscode.extensions.getExtension(dependency.extensionId)) {
        throw new Error('Competing Turtle extension present: use the isolated DDTA profile.');
    }
    const externalServer = config.get<string>('externalServer', '');
    const externalRoot = config.get<string>('externalRoot', '');
    if (!externalServer || !fs.existsSync(externalServer) || !externalRoot) {
        throw new Error('Configure the standalone Turtle server and disposable workspace.');
    }
    log.appendLine(`Standalone dependency: ${dependency.extensionId}@${dependency.version}`);
    const server = path.resolve(context.extensionPath, '..', 'server');
    const adjacentCommon = path.resolve(server, '..', 'common');
    const common = fs.existsSync(path.join(adjacentCommon, 'ddta_engine'))
        ? adjacentCommon : path.resolve(server, '..', '..', 'common');
    if (!fs.existsSync(path.join(common, 'ddta_engine'))) {
        throw new Error('DDTA common engine library is missing.');
    }
    const options: ServerOptions = {
        command: config.get<string>('python', 'python'),
        args: ['-B', '-m', 'ddta_workspace.lsp_server', '--project', root, '--output', output, '--external-server', externalServer, '--external-root', externalRoot, ...(config.get<boolean>('debugTrace', false) ? ['--trace'] : [])],
        options: { cwd: root, env: { ...process.env, PYTHONPATH: [server, common].join(path.delimiter), PYTHONDONTWRITEBYTECODE: '1' } }
    };
    const watcher = vscode.workspace.createFileSystemWatcher('**/*.{ttl,md,json,yaml,yml,rq}');
    context.subscriptions.push(watcher);
    const clientOptions: LanguageClientOptions = {
        documentSelector: [{ scheme: 'file', language: 'turtle' },
            { scheme: 'file', language: 'markdown' }],
        synchronize: { fileEvents: watcher },
        outputChannel: log,
        middleware: {
            provideCompletionItem: async (document, position, completionContext, token, next) => {
                const result = await next(document, position, completionContext, token);
                if (config.get<boolean>('debugTrace', false)) {
                    const count = Array.isArray(result) ? result.length : result?.items.length ?? 0;
                    log.appendLine(`Client completion ${document.uri.toString()} v${document.version} ${position.line}:${position.character}: ${count} items`);
                }
                return result;
            }
        }
    };
    const service = new LanguageClient('ddta', 'DDTA Language Server', options, clientOptions);
    client = service;
    try {
        await service.start();
        log.appendLine('PASS: Language Server initialized');
    } catch (error) {
        log.appendLine(`FAIL: Language Server startup: ${String(error)}`);
        log.show(true);
        throw error;
    }
    registerDocumentationCommands(context, service);
    registerViewCommands(context, service);
    const contextual = registerContextAuthoring(context, service, root, watcher);
    const runCheck = async (): Promise<void> => {
        try {
            await checkSession(service, root, log);
            void vscode.window.showInformationMessage('DDTA: startup checks passed');
        } catch (error) {
            log.appendLine(`FAIL: ${String(error)}`);
            log.show(true);
            void vscode.window.showErrorMessage(`DDTA checks: ${String(error)}`);
        }
    };
    context.subscriptions.push(vscode.commands.registerCommand('ddta.checkSession', runCheck));
    // Reload through the shared knowledge service; never parse OWL in the client.
    context.subscriptions.push(vscode.commands.registerCommand('ddta.reloadKnowledge', async () => {
        contextual.pauseVisualization();
        try {
            const status = await service.sendRequest<{knowledgeRevision: string | null; knowledgeError: string | null}>('ddta/reloadKnowledge', {});
            if (status.knowledgeError) {
                void vscode.window.showErrorMessage(`DDTA knowledge: ${status.knowledgeError}`);
            } else {
                void vscode.window.showInformationMessage(`DDTA knowledge: ${status.knowledgeRevision}`);
            }
        } catch (error) { void vscode.window.showErrorMessage(`DDTA: ${String(error)}`); }
        finally { void contextual.reloadVisualization(); }
    }));
    // Commands share the same server and snapshot pipeline as live diagnostics.
    context.subscriptions.push(vscode.commands.registerCommand('ddta.analyze', async () => {
        try {
            const uri = await vscode.window.withProgress({location: vscode.ProgressLocation.Notification, title: 'DDTA project analysis'},
                () => service.sendRequest<string>('ddta/analyze', {}));
            await vscode.commands.executeCommand('markdown.showPreview', vscode.Uri.parse(uri));
        } catch (error) { void vscode.window.showErrorMessage(`DDTA: ${String(error)}`); }
    }));
    // VS-MOD-04: use the registry, not specialist names in the client.
    context.subscriptions.push(vscode.commands.registerCommand('ddta.manageEngines', async () => {
        try {
            type EngineState = {id: string; enabled: boolean; registered: boolean; configured: boolean};
            const states = await service.sendRequest<EngineState[]>('ddta/listEngines', {});
            const items = states.filter(state => state.registered || state.enabled).map(state => ({
                label: state.id,
                description: state.enabled ? 'Enabled' : 'Disabled',
                detail: state.registered
                    ? (state.configured ? 'Session configuration' : 'Default options if enabled')
                    : 'Unavailable — can be disabled',
                state
            }));
            const choice = await vscode.window.showQuickPick(items, {
                placeHolder: 'Select an engine to enable or disable for this session'
            });
            if (!choice) return;
            const enabled = !choice.state.enabled;
            await service.sendRequest<EngineState[]>('ddta/setEngineEnabled', {
                id: choice.state.id, enabled
            });
            void vscode.window.showInformationMessage(`DDTA ${choice.state.id}: ${enabled ? 'enabled' : 'disabled'}`);
        } catch (error) { void vscode.window.showErrorMessage(`DDTA: ${String(error)}`); }
    }));
    if (config.get<boolean>('startupCheck', false)) void runCheck();
}

/** Stop the protocol client and its child process on extension shutdown. */
export async function deactivate(): Promise<void> {
    await client?.stop();
}
