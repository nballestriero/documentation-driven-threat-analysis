/** DDTA transport and commands. Semantic services remain in Python. VS-ARCH-02. */
import * as vscode from 'vscode';
import * as path from 'path';
import * as fs from 'fs';
import { LanguageClient, LanguageClientOptions, ServerOptions } from 'vscode-languageclient/node';

let client: LanguageClient | undefined;

/** Read-only end-to-end probe for the disposable measurement fixture.
 * VS-EDIT-01–03, VS-DIAG-01, VS-RPT-01. Use VS Code providers, not direct
 * Python calls. Check semantic IRI details to exclude native word suggestions.
 */
async function checkSession(service: LanguageClient, root: string,
                            log: vscode.OutputChannel): Promise<void> {
    // VS-ENV-02: verify the independent syntax provider on an excluded probe.
    const probe = await vscode.workspace.openTextDocument(path.join(root, 'syntax-probe.ttl'));
    await vscode.window.showTextDocument(probe, {preview: false, preserveFocus: true});
    if (probe.languageId !== 'turtle') throw new Error(`Unexpected language: ${probe.languageId}`);
    const invalid = '@prefix ex: <urn:demo:> .\nex:SyntaxProbe a ex:Thing';
    const valid = invalid + ' .\n';
    // Only the disposable, excluded probe is edited; the model stays intact.
    const setProbe = async (text: string): Promise<void> => {
        if (probe.getText() !== text) {
            const edit = new vscode.WorkspaceEdit();
            edit.replace(probe.uri, new vscode.Range(probe.positionAt(0),
                probe.positionAt(probe.getText().length)), text);
            if (!await vscode.workspace.applyEdit(edit)) throw new Error('Cannot edit syntax probe.');
        }
        if (!await probe.save()) throw new Error('Cannot save disposable syntax probe.');
    };
    const hasSyntaxError = (): boolean => vscode.languages.getDiagnostics(probe.uri).some(entry =>
        entry.severity === vscode.DiagnosticSeverity.Error && entry.source !== 'DDTA Turtle');
    const waitSyntax = async (expected: boolean): Promise<boolean> => {
        for (let attempt = 0; attempt < 100; attempt++) {
            if (hasSyntaxError() === expected) return true;
            await new Promise(resolve => setTimeout(resolve, 200));
        }
        return false;
    };
    try {
        await setProbe(invalid);
        if (!await waitSyntax(true)) throw new Error('External syntax provider did not report the excluded probe error.');
        log.appendLine('PASS external Turtle syntax diagnostic');
    } finally {
        await setProbe(valid);
    }
    if (!await waitSyntax(false)) throw new Error('External syntax diagnostic did not clear after correction.');
    log.appendLine('PASS external Turtle syntax recovery');
    const health = await service.sendRequest<{project: string; documents: number; parseComplete: boolean}>('ddta/health', {});
    log.appendLine(`Health: ${JSON.stringify(health)}`);
    if (health.project !== 'measurement-demo' || !health.parseComplete) {
        throw new Error('Probe requires the unmodified measurement-demo fixture.');
    }
    const document = await vscode.workspace.openTextDocument(path.join(root, 'model', 'functions.ttl'));
    const text = document.getText();
    const probes = [
        ['class', 'a d:Function', 'd:Function', 'https://w3id.org/ddta/core#Function'],
        ['property', '; d:hasOutputContract', 'd:hasOutputContract', 'https://w3id.org/ddta/core#hasOutputContract'],
        ['individual', 'd:hasOutputContract ex:Output', 'ex:Output', 'urn:demo:Output']
    ];
    const failures: string[] = [];
    for (const [name, marker, label, iri] of probes) {
        const start = text.indexOf(marker);
        if (start < 0) throw new Error(`Missing fixture marker: ${marker}`);
        const at = document.positionAt(start + marker.length);
        const result = await vscode.commands.executeCommand<vscode.CompletionList>(
            'vscode.executeCompletionItemProvider', document.uri, at);
        const found = (result?.items ?? []).some(item =>
            (typeof item.label === 'string' ? item.label : item.label.label) === label && item.detail === iri);
        log.appendLine(`${found ? 'PASS' : 'FAIL'} completion ${name}: ${label} (${result?.items.length ?? 0} items)`);
        if (!found) failures.push(name);
    }
    const at = document.positionAt(text.indexOf('d:hasOutputContract') + 4);
    const hovers = await vscode.commands.executeCommand<vscode.Hover[]>('vscode.executeHoverProvider', document.uri, at);
    const hoverFound = (hovers ?? []).some(hover => hover.contents.some(content =>
        (typeof content === 'string' ? content : content.value).includes('contratto')));
    log.appendLine(`${hoverFound ? 'PASS' : 'FAIL'} hover`);
    if (!hoverFound) failures.push('hover');
    // Manual analysis is sent through the real client. It also publishes the
    // current diagnostics; the report is written only to the configured output.
    const report = await service.sendRequest<string>('ddta/analyze', {});
    const reportPath = vscode.Uri.parse(report).fsPath;
    const jsonPath = path.join(path.dirname(reportPath), 'report.json');
    const reportFound = fs.existsSync(reportPath) && fs.existsSync(jsonPath) &&
        JSON.parse(fs.readFileSync(jsonPath, 'utf8')).engines.some(
            (engine: {id: string; status: string}) => engine.id === 'contracts' && engine.status === 'completed');
    log.appendLine(`${reportFound ? 'PASS' : 'FAIL'} report: ${report}`);
    if (!reportFound) failures.push('report');
    // Diagnostic delivery is asynchronous relative to the analysis response.
    let diagnosticFound = false;
    for (let attempt = 0; attempt < 30 && !diagnosticFound; attempt++) {
        diagnosticFound = vscode.languages.getDiagnostics().some(([uri, entries]) =>
            uri.fsPath.toLowerCase().startsWith(root.toLowerCase() + path.sep) &&
            entries.some(entry => entry.code === 'DDTA-RC-NO-SEMANTIC-OVERLAP' && entry.source === 'DDTA contracts'));
        if (!diagnosticFound) await new Promise(resolve => setTimeout(resolve, 200));
    }
    log.appendLine(`${diagnosticFound ? 'PASS' : 'FAIL'} diagnostic publication`);
    if (!diagnosticFound) failures.push('diagnostics');
    if (failures.length) throw new Error(`Failed checks: ${failures.join(', ')}`);
    log.appendLine('PASS: DDTA editor startup checks');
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
    const schema = config.get<string>('schema', '');
    const output = config.get<string>('reportRoot', '');
    if (!schema || !output) {
        log.appendLine('FAIL: missing schema or report configuration');
        void vscode.window.showErrorMessage('DDTA: configure ddta.schema and ddta.reportRoot.');
        return;
    }
    // VS-ENV-01: activation alone does not establish version compatibility.
    const dependencyFile = path.resolve(context.extensionPath, '..', 'editor-dependencies.json');
    const dependencies: {id: string; version: string}[] = JSON.parse(fs.readFileSync(dependencyFile, 'utf8')).extensions;
    for (const required of dependencies) {
        const installed = vscode.extensions.getExtension(required.id);
        if (!installed || installed.packageJSON.version !== required.version) {
            throw new Error(`Required editor dependency: ${required.id}@${required.version}`);
        }
        await installed.activate();
        if (!installed.isActive) throw new Error(`Dependency inactive: ${required.id}`);
        log.appendLine(`PASS dependency: ${required.id}@${required.version}`);
    }
    const server = path.resolve(context.extensionPath, '..', 'server');
    const options: ServerOptions = {
        command: config.get<string>('python', 'python'),
        args: ['-B', '-m', 'ddta_workspace.lsp_server', '--project', root, '--schema', schema, '--output', output, '--external-syntax', ...(config.get<boolean>('debugTrace', false) ? ['--trace'] : [])],
        options: { cwd: root, env: { ...process.env, PYTHONPATH: server, PYTHONDONTWRITEBYTECODE: '1' } }
    };
    const watcher = vscode.workspace.createFileSystemWatcher('**/*.ttl');
    context.subscriptions.push(watcher);
    const clientOptions: LanguageClientOptions = {
        documentSelector: [{ scheme: 'file', language: 'turtle' }],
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
    // Commands share the same server and snapshot pipeline as live diagnostics.
    context.subscriptions.push(vscode.commands.registerCommand('ddta.analyze', async () => {
        try {
            const uri = await vscode.window.withProgress({location: vscode.ProgressLocation.Notification, title: 'DDTA project analysis'},
                () => service.sendRequest<string>('ddta/analyze', {}));
            await vscode.commands.executeCommand('markdown.showPreview', vscode.Uri.parse(uri));
        } catch (error) { void vscode.window.showErrorMessage(`DDTA: ${String(error)}`); }
    }));
    for (const [command, enabled] of [['enableContracts', true], ['disableContracts', false]] as const) {
        context.subscriptions.push(vscode.commands.registerCommand(`ddta.${command}`, async () => {
            try {
                await service.sendRequest('ddta/setContracts', { enabled });
                void vscode.window.showInformationMessage(`DDTA Contracts: ${enabled ? 'enabled' : 'disabled'}`);
            } catch (error) { void vscode.window.showErrorMessage(`DDTA: ${String(error)}`); }
        }));
    }
    if (config.get<boolean>('startupCheck', false)) void runCheck();
}

/** Stop the protocol client and its child process on extension shutdown. */
export async function deactivate(): Promise<void> {
    await client?.stop();
}
