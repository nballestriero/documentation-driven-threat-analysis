/** VS Code adapter for immutable documentary and Turtle views. */
import * as vscode from 'vscode';
import { LanguageClient } from 'vscode-languageclient/node';
import { randomUUID } from 'crypto';
import { ViewPort, ViewResult, chooseViewSource, runView, summarizeView } from './view_flow';

const scheme = 'ddta-view';

interface Preview {
    text: string;
    view: ViewResult;
}

/** Virtual documents never become files in the model or LSP source selection. */
class ViewPreviews implements vscode.TextDocumentContentProvider {
    private readonly entries = new Map<string, Preview>();

    provideTextDocumentContent(uri: vscode.Uri): string {
        const entry = this.entries.get(uri.toString());
        if (!entry) throw new Error('Unknown DDTA view preview.');
        return entry.text;
    }

    get(uri: vscode.Uri): ViewResult | undefined {
        return this.entries.get(uri.toString())?.view;
    }

    close(document: vscode.TextDocument): void {
        if (document.uri.scheme === scheme) this.entries.delete(document.uri.toString());
    }

    private async open(view: ViewResult, path: string, text: string,
        column: vscode.ViewColumn): Promise<void> {
        const uri = vscode.Uri.from({scheme, path, query: randomUUID()});
        this.entries.set(uri.toString(), {text, view});
        try {
            const document = await vscode.workspace.openTextDocument(uri);
            await vscode.window.showTextDocument(document, {viewColumn: column, preview: false});
        } catch (error) {
            this.entries.delete(uri.toString());
            throw error;
        }
    }

    async show(view: ViewResult): Promise<void> {
        const revision = '-r' + view.result.revision;
        if (view.kind === 'composition') {
            const partial = view.result.rdfComplete ? '' : '-partial-rdf';
            const scope = view.result.scope === 'partial' ? '-partial-scope' : '';
            await this.open(view, '/composition' + revision + partial + scope + '.ttl',
                view.result.turtle!, vscode.ViewColumn.Active);
            await this.open(view, '/composition-evidence' + revision + '.txt',
                summarizeView(view), vscode.ViewColumn.Beside);
        } else {
            await this.open(view, '/document-selection' + revision + '.txt',
                summarizeView(view), vscode.ViewColumn.Active);
        }
    }
}

/** Register read-only commands without extending the Turtle language client. */
export function registerViewCommands(context: vscode.ExtensionContext, service: LanguageClient): void {
    const previews = new ViewPreviews();
    context.subscriptions.push(
        vscode.workspace.registerTextDocumentContentProvider(scheme, previews),
        vscode.workspace.onDidCloseTextDocument(document => previews.close(document)),
    );
    let active = false;
    const port: ViewPort = {
        request: <T>(method: string, params: object) => service.sendRequest<T>(method, params),
        pick: async (items, prompt) =>
            (await vscode.window.showQuickPick(items, {placeHolder: prompt,
                ignoreFocusOut: true}))?.key,
        pickMany: async (items, prompt) =>
            (await vscode.window.showQuickPick(items, {placeHolder: prompt,
                canPickMany: true, ignoreFocusOut: true}))?.map(item => item.key),
        input: async prompt => vscode.window.showInputBox({prompt, ignoreFocusOut: true}),
        confirmStaleSource: async projectPath => {
            const answer = await vscode.window.showWarningMessage(
                'The view is stale. Open the current source ' + projectPath +
                ' without applying any captured position?',
                {modal: true}, 'Open current source');
            return answer === 'Open current source';
        },
        confirmPartial: async result => {
            const omitted = result.sources.filter(s => s.status !== 'ready')
                .map(s => s.projectPath + ' (' + s.status + ')').join('\n');
            const selected = await vscode.window.showWarningMessage(
                'Some selected RDF sources are incomplete or unavailable. Compose only the available sources?',
                {modal: true, detail: omitted}, 'Compose partial RDF');
            return selected === 'Compose partial RDF';
        },
    };
    const guarded = async (action: () => Promise<void>): Promise<void> => {
        if (active) {
            void vscode.window.showWarningMessage('DDTA: A view command is already active.');
            return;
        }
        active = true;
        try {
            await action();
        } catch (error) {
            void vscode.window.showErrorMessage('DDTA: ' + String(error));
        } finally {
            active = false;
        }
    };
    const show = async (kind: ViewResult['kind']) => guarded(async () => {
        const view = await runView(port, kind);
        if (view) await previews.show(view);
    });
    context.subscriptions.push(
        vscode.commands.registerCommand('ddta.selectDocuments', () => show('selection')),
        vscode.commands.registerCommand('ddta.composeTurtle', () => show('composition')),
        vscode.commands.registerCommand('ddta.openViewSource', () => guarded(async () => {
            const document = vscode.window.activeTextEditor?.document;
            const view = document && previews.get(document.uri);
            if (!view) throw new Error('Open a DDTA document selection or composition preview first.');
            const uri = await chooseViewSource(port, view);
            if (!uri) return;
            const source = vscode.Uri.parse(uri);
            if (source.scheme !== 'file') throw new Error('Expected an original file URI.');
            await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(source),
                {preview: false, viewColumn: vscode.ViewColumn.Active});
        })),
    );
}
