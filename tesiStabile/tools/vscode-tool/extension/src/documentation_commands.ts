/** VS Code adapter for the contract-driven documentary authoring flow. */
import * as vscode from 'vscode';
import { LanguageClient } from 'vscode-languageclient/node';
import { randomUUID } from 'crypto';
import { AuthoringPort, Draft, createDocument } from './authoring_flow';

const previewScheme = 'ddta-draft';

/** Keep immutable preview text separate from editable project source buffers. */
class DraftPreviews implements vscode.TextDocumentContentProvider {
    private readonly texts = new Map<string, string>();

    provideTextDocumentContent(uri: vscode.Uri): string {
        const text = this.texts.get(uri.toString());
        if (text === undefined) throw new Error('Unknown DDTA draft preview.');
        return text;
    }

    async show(draft: Draft): Promise<void> {
        const uri = vscode.Uri.from({scheme: previewScheme,
            path: '/' + draft.projectPath, query: randomUUID()});
        this.texts.set(uri.toString(), draft.markdown);
        try {
            const document = await vscode.workspace.openTextDocument(uri);
            await vscode.window.showTextDocument(document, {preview: false});
        } catch (error) {
            this.texts.delete(uri.toString());
            throw error;
        }
    }

    close(document: vscode.TextDocument): void {
        if (document.uri.scheme === previewScheme) this.texts.delete(document.uri.toString());
    }
}

/** Register a single command and its read-only preview provider. */
export function registerDocumentationCommands(
    context: vscode.ExtensionContext, service: LanguageClient,
): void {
    const previews = new DraftPreviews();
    context.subscriptions.push(
        vscode.workspace.registerTextDocumentContentProvider(previewScheme, previews),
        vscode.workspace.onDidCloseTextDocument(document => previews.close(document)),
    );
    let active = false;
    context.subscriptions.push(vscode.commands.registerCommand('ddta.createDocument', async () => {
        if (active) {
            void vscode.window.showWarningMessage('DDTA: Document creation is already active.');
            return;
        }
        active = true;
        const port: AuthoringPort = {
            request: <T>(method: string, params: object) => service.sendRequest<T>(method, params),
            pick: async (items, prompt) =>
                (await vscode.window.showQuickPick(items, {placeHolder: prompt,
                    ignoreFocusOut: true}))?.key,
            pickMany: async (items, prompt) =>
                (await vscode.window.showQuickPick(items, {placeHolder: prompt,
                    canPickMany: true, ignoreFocusOut: true}))?.map(item => item.key),
            input: async prompt => vscode.window.showInputBox({prompt, ignoreFocusOut: true}),
            confirm: async draft => {
                await previews.show(draft);
                const warning = draft.scope === 'partial' ?
                    '\nPartial scope: global identifier availability is not established.' : '';
                const selected = await vscode.window.showWarningMessage(
                    'Review the preview, then create ' + draft.projectPath + ' without replacing existing files?' + warning,
                    {modal: false},
                    'Create document',
                );
                return selected === 'Create document';
            },
        };
        try {
            const created = await createDocument(port);
            if (!created) return;
            if (created.warning) void vscode.window.showWarningMessage(
                'Created ' + created.projectPath + ', but indexing is incomplete: ' + created.warning);
            try {
                const document = await vscode.workspace.openTextDocument(vscode.Uri.parse(created.uri));
                await vscode.window.showTextDocument(document, {preview: false});
            } catch (error) {
                void vscode.window.showWarningMessage('Created ' + created.projectPath +
                    ', but could not open it: ' + String(error));
            }
        } catch (error) {
            void vscode.window.showErrorMessage('DDTA: ' + String(error));
        } finally {
            active = false;
        }
    }));
}
