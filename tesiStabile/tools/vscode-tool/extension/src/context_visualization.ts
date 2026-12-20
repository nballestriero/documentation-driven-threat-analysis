/** Native VS Code presentation for VIS-INT01; Mermaid is an opaque artifact. */
import * as vscode from 'vscode';
import type { ViewPort } from './view_flow';
import { VisualizationFlow } from './visualization_flow';
import type { TurtleSource } from './visualization_flow';

const scheme = 'ddta-visualization';
const uri = vscode.Uri.parse(scheme + ':/Visualization.md');

export function isVisualizationContextUri(value: vscode.Uri): boolean {
    return value.scheme === scheme;
}

export class ContextVisualization implements vscode.TextDocumentContentProvider, vscode.Disposable {
    private readonly changes = new vscode.EventEmitter<vscode.Uri>();
    readonly onDidChange = this.changes.event;
    private readonly registration: vscode.Disposable;
    private readonly flow: VisualizationFlow;
    private text = '## DDTA Visualization\n\nWaiting for contextual Turtle.\n';
    private readonly key: string;

    constructor(port: Pick<ViewPort, 'request'>, private readonly storage: vscode.Memento,
        root: string) {
        this.key = 'ddta.visualizationPreset:' + root;
        const saved = storage.get<unknown>(this.key);
        this.flow = new VisualizationFlow(port, markdown => {
            if (this.text === markdown) return;
            this.text = markdown;
            this.changes.fire(uri);
        }, typeof saved === 'string' ? saved : undefined);
        this.registration = vscode.workspace.registerTextDocumentContentProvider(scheme, this);
    }

    provideTextDocumentContent(): string { return this.text; }
    invalidate(message: string): void { this.flow.invalidate(message); }
    refresh(source: TurtleSource): Promise<void> { return this.flow.refresh(source); }
    pause(): void { this.flow.pause(); }
    reload(): Promise<void> { return this.flow.reload(); }

    async open(): Promise<void> {
        // Open the tab immediately; rendering can complete independently.
        void this.flow.open();
        const document = await vscode.workspace.openTextDocument(uri);
        try {
            await vscode.commands.executeCommand('markdown.showLockedPreviewToSide', document.uri);
        } catch {
            await vscode.window.showTextDocument(document, {
                viewColumn: vscode.ViewColumn.Beside, preserveFocus: true, preview: false,
            });
        }
    }

    async choosePreset(): Promise<void> {
        try {
            const menu = await this.flow.menu();
            const current = this.flow.current(menu);
            const choice = await vscode.window.showQuickPick(menu.presets.map(p => ({
                label: p.name, description: p.id === current ? 'Current view' : '',
                detail: p.description, id: p.id,
            })), {placeHolder: 'Choose DDTA visualization view'});
            if (!choice) return;
            await this.flow.select(choice.id);
            await this.storage.update(this.key, choice.id);
        } catch (error) {
            void vscode.window.showErrorMessage('DDTA visualization: ' + String(error));
        }
    }

    dispose(): void {
        this.flow.dispose();
        this.registration.dispose();
        this.changes.dispose();
    }
}
