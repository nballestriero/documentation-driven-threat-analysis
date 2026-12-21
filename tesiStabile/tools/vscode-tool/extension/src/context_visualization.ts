/** VIS-INT02: one integrated VS Code tab, plus the native reference preview. */
import * as vscode from 'vscode';
import { readFile } from 'node:fs/promises';
import type { ViewPort } from './view_flow';
import { VisualizationFlow } from './visualization_flow';
import type { TurtleSource, VisualizationOutput } from './visualization_flow';
import type { StoredViews, ViewPresentation } from './visualization_state';
import { visualizationHtml } from './visualization_panel';

const scheme = 'ddta-visualization';
const uri = vscode.Uri.parse(scheme + ':/Visualization.md');

export function isVisualizationContextUri(value: vscode.Uri): boolean {
    return value.scheme === scheme;
}

/** Preserve native Markdown as an independent presentation of the same artifact. */
export function referenceMarkdown(output: VisualizationOutput): string {
    const label = (value: string) => value.replace(/[\r\n]+/g, ' ')
        .replace(/[\\`*_{}\[\]()#+.!<>|]/g, '\\$&');
    const fence = (language: string, value: string) => {
        let length = 3;
        for (const match of value.matchAll(/`+/g)) length = Math.max(length, match[0].length + 1);
        return '`'.repeat(length) + language + '\n' + value + '\n' + '`'.repeat(length);
    };
    const blocks = ['## ' + label(output.title)];
    if (output.mermaid !== null) blocks.push(fence('mermaid', output.mermaid));
    else blocks.push(label(output.message));
    if (output.diagnostics.length) blocks.push('**Visualization diagnostics**', fence('text',
        output.diagnostics.map(d => d.severity + ' ' + d.code + ': ' + d.message).join('\n')));
    return blocks.join('\n\n') + '\n';
}

export class ContextVisualization implements vscode.TextDocumentContentProvider, vscode.Disposable {
    private readonly changes = new vscode.EventEmitter<vscode.Uri>();
    readonly onDidChange = this.changes.event;
    private readonly registration: vscode.Disposable;
    private readonly flow: VisualizationFlow;
    private readonly key: string;
    private panel: vscode.WebviewPanel | null = null;
    private ready = false;
    private referenceActive = false;
    private disposed = false;
    private view: ViewPresentation | null = null;
    private output: VisualizationOutput = {generation: 0, status: 'waiting', title: 'DDTA Visualization',
        message: 'Waiting for contextual Turtle.', mermaid: null, diagnostics: []};
    private storageTail: Promise<void> = Promise.resolve();

    constructor(port: Pick<ViewPort, 'request'>, private readonly storage: vscode.Memento,
        root: string, private readonly extensionUri: vscode.Uri) {
        this.key = 'ddta.visualizationViews:' + root;
        this.flow = new VisualizationFlow(port, {
            view: view => { this.view = view; this.post({kind: 'view', view}); },
            output: output => {
                this.output = output;
                this.changes.fire(uri);
                this.post({kind: 'output', output});
            },
            persist: state => this.persist(state),
        }, storage.get<unknown>(this.key));
        this.registration = vscode.workspace.registerTextDocumentContentProvider(scheme, this);
    }

    private persist(state: StoredViews): void {
        // Serialize writes so fast checkbox edits can never restore an older state.
        this.storageTail = this.storageTail.then(async () => {
            await this.storage.update(this.key, state);
        }).catch(error => {
            void vscode.window.showWarningMessage('DDTA visualization settings: ' + String(error));
        });
    }

    private post(message: object): void {
        if (this.panel && this.ready && !this.disposed) {
            void this.panel.webview.postMessage(message).then(undefined, () => undefined);
        }
    }

    /** Deliver packaged assets once, from the trusted extension host. */
    private async sendRendererAssets(panel: vscode.WebviewPanel): Promise<void> {
        try {
            const [script, style] = await Promise.all([
                readFile(vscode.Uri.joinPath(this.extensionUri, 'out', 'webview', 'renderer.js').fsPath, 'utf8'),
                readFile(vscode.Uri.joinPath(this.extensionUri, 'media', 'renderer.css').fsPath, 'utf8'),
            ]);
            if (this.panel === panel && !this.disposed) {
                await panel.webview.postMessage({kind: 'rendererAssets', script, style});
            }
        } catch (error) {
            if (this.panel === panel && !this.disposed) {
                this.post({kind: 'rendererAssetsError', error: String(error)});
            }
        }
    }

    provideTextDocumentContent(): string { return referenceMarkdown(this.output); }
    invalidate(message: string): void { this.flow.invalidate(message); }
    refresh(source: TurtleSource): Promise<void> { return this.flow.refresh(source); }
    pause(): void { this.flow.pause(); }
    reload(): Promise<void> { return this.flow.reload(); }

    async open(): Promise<void> {
        if (this.disposed) return;
        if (this.panel) {
            this.panel.reveal(vscode.ViewColumn.Beside, true);
            return;
        }
        const panel = vscode.window.createWebviewPanel('ddta.contextVisualization', 'DDTA Visualization',
            {viewColumn: vscode.ViewColumn.Beside, preserveFocus: true}, {
                enableScripts: true, retainContextWhenHidden: true,
                localResourceRoots: [
                    vscode.Uri.joinPath(this.extensionUri, 'out', 'webview'),
                    vscode.Uri.joinPath(this.extensionUri, 'media'),
                ],
            });
        this.panel = panel;
        this.ready = false;
        const listener = panel.webview.onDidReceiveMessage(message => {
            if (this.panel !== panel || this.disposed || typeof message !== 'object' || message === null) return;
            if (message.kind === 'ready') {
                this.ready = true;
                void this.sendRendererAssets(panel);
                if (this.view) this.post({kind: 'view', view: this.view});
                this.post({kind: 'output', output: this.output});
            } else if (message.kind === 'action') {
                void this.flow.action(message.action);
            } else if (message.kind === 'reference') {
                void this.openReference();
            }
        });
        panel.onDidDispose(() => {
            listener.dispose();
            if (this.panel === panel) {
                this.panel = null; this.ready = false;
                if (!this.referenceActive) this.flow.close();
            }
        });
        panel.webview.html = visualizationHtml(panel.webview, this.extensionUri);
        await this.flow.open();
    }

    async openReference(): Promise<void> {
        if (this.disposed) return;
        this.referenceActive = true;
        if (!this.panel) void this.flow.open();
        const document = await vscode.workspace.openTextDocument(uri);
        try {
            await vscode.commands.executeCommand('markdown.showLockedPreviewToSide', document.uri);
        } catch {
            await vscode.window.showTextDocument(document, {
                viewColumn: vscode.ViewColumn.Beside, preserveFocus: true, preview: false,
            });
        }
    }

    /** Keep a keyboard-accessible native alternative to the direct tabs. */
    async choosePreset(): Promise<void> {
        try {
            await this.open();
            const menu = await this.flow.menu();
            const current = this.flow.current();
            const choice = await vscode.window.showQuickPick([
                ...menu.presets.map(p => ({label: p.name, description: p.id === current ? 'Current view' : '',
                    detail: p.description, id: p.id})),
                {label: 'Personalizzata', description: current === '@custom' ? 'Current view' : '',
                    detail: 'Configurazione locale modificabile', id: '@custom'},
            ], {placeHolder: 'Choose DDTA visualization view'});
            if (choice) await this.flow.action({kind: 'select', id: choice.id}, true);
        } catch (error) {
            void vscode.window.showErrorMessage('DDTA visualization: ' + String(error));
        }
    }

    dispose(): void {
        this.disposed = true;
        this.flow.dispose();
        this.panel?.dispose();
        this.registration.dispose();
        this.changes.dispose();
    }
}
