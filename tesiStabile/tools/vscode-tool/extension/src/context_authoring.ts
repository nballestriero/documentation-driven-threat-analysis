/** Native VS Code presentation of the contextual default (DOC05-E01/E02/E03). */
import * as vscode from 'vscode';
import * as path from 'path';
import type { LanguageClient } from 'vscode-languageclient/node';
import { ContextVisualization, isVisualizationContextUri } from './context_visualization';
import { ContextTextView, isTextContextUri } from './context_text';
import {
    ContextViewRequests, requestViewContext,
} from './view_flow';
import type {
    ContextSelectionAction, ContextView, ManualContextSelection,
    TreeDocument, ViewContext, ViewPort,
} from './view_flow';

const scheme = 'ddta-context';
const treeId = 'ddta.contextDocuments';
const commandId = 'ddta.openContextualAuthoring';
const nodeCommand = 'ddta.openContextDocument';
const includeBranchCommand = 'ddta.includeContextBranch';
const excludeBranchCommand = 'ddta.excludeContextBranch';
const selectAllCommand = 'ddta.selectAllContextDocuments';
const clearCommand = 'ddta.clearContextSelection';
const resetCommand = 'ddta.resetContextSelection';
const pinCommand = 'ddta.pinContextSelection';
const unpinCommand = 'ddta.unpinContextSelection';
const openTextCommand = 'ddta.openComposedDocumentation';
const filterTextCommand = 'ddta.filterComposedSections';
const resetTextCommand = 'ddta.resetComposedSections';
const toggleTextLayoutCommand = 'ddta.toggleComposedDocumentationLayout';
const previewUri = vscode.Uri.parse(scheme + ':/Context.ttl');
const defaultRefreshDelayMs = 2000;
const minRefreshDelayMs = 250;
const maxRefreshDelayMs = 30000;

/** Local, workspace-scoped persistence contract (not an LSP contract). */
interface StoredPin {
    readonly contractVersion: 1;
    readonly paths: readonly string[];
}

/** Reject unsupported versions and noncanonical paths rather than migrate. */
function readPin(value: unknown): StoredPin | undefined {
    if (typeof value !== 'object' || value === null) return undefined;
    const record = value as Partial<StoredPin>;
    const paths = record.paths;
    if (record.contractVersion !== 1 || Object.keys(record).length !== 2 ||
        !Array.isArray(paths) || !paths.every(item =>
            typeof item === 'string' && !item.includes('\\') &&
            !/^[A-Za-z]:/.test(item) && item.split('/').every(part =>
                part !== '' && part !== '.' && part !== '..')) ||
        new Set(paths).size !== paths.length) return undefined;
    return {contractVersion: 1, paths: [...paths].sort()};
}

interface Anchor {
    path: string;
    column: vscode.ViewColumn;
}

/** Present only the parent edges already projected by Python. */
class DocumentTreeProvider implements vscode.TreeDataProvider<TreeDocument>, vscode.Disposable {
    private readonly changes = new vscode.EventEmitter<TreeDocument | undefined>();
    readonly onDidChangeTreeData = this.changes.event;
    private documents: TreeDocument[] = [];
    private included = new Set<string>();
    private currentPath: string | null = null;
    private selectable = false;
    private counts = new Map<string, {selected: number; total: number}>();
    private children = new Map<string | null, TreeDocument[]>();

    /** Project captured node state; aggregate branch counts only for display. */
    update(context: ViewContext | null, paths: readonly string[] | null): void {
        if (context !== null) this.documents = context.documents;
        this.selectable = paths !== null;
        this.included = new Set(paths ?? []);
        this.children.clear();
        for (const document of this.documents) {
            const group = this.children.get(document.parentPath) ?? [];
            group.push(document);
            this.children.set(document.parentPath, group);
        }
        this.counts.clear();
        const stack = [...(this.children.get(null) ?? [])];
        const order: TreeDocument[] = [];
        while (stack.length) {
            const node = stack.pop()!;
            order.push(node);
            stack.push(...(this.children.get(node.projectPath) ?? []));
        }
        for (const node of order.reverse()) {
            const count = {selected: this.included.has(node.projectPath) ? 1 : 0, total: 1};
            for (const child of this.children.get(node.projectPath) ?? []) {
                const childCount = this.counts.get(child.projectPath)!;
                count.selected += childCount.selected;
                count.total += childCount.total;
            }
            this.counts.set(node.projectPath, count);
        }
        this.changes.fire(undefined);
    }

    /** Editor focus is independent of the pinned selection. */
    setCurrent(path: string | null): void {
        if (this.currentPath === path) return;
        this.currentPath = path;
        this.changes.fire(undefined);
    }

    getChildren(node?: TreeDocument): TreeDocument[] {
        return this.children.get(node?.projectPath ?? null) ?? [];
    }

    getTreeItem(node: TreeDocument): vscode.TreeItem {
        const children = this.getChildren(node);
        const item = new vscode.TreeItem(node.identifier ?? node.projectPath,
            children.length ? vscode.TreeItemCollapsibleState.Expanded :
                vscode.TreeItemCollapsibleState.None);
        item.id = node.projectPath;
        const current = node.projectPath === this.currentPath;
        const included = this.included.has(node.projectPath);
        const anomaly = !['root', 'attached', 'project-document'].includes(node.treeStatus);
        const count = this.counts.get(node.projectPath);
        const branch = this.selectable && count && count.total > 1
            ? 'branch ' + count.selected + '/' + count.total : '';
        item.description = [current ? 'current' : '', included ? 'included' : '',
            branch, anomaly ? node.treeStatus : ''].filter(Boolean).join(' · ');
        if (this.selectable) {
            // Checkboxes always refer to this document, not its descendants.
            item.checkboxState = included ? vscode.TreeItemCheckboxState.Checked :
                vscode.TreeItemCheckboxState.Unchecked;
            item.contextValue = children.length ? 'ddtaContextBranch' : 'ddtaContextDocument';
        }
        item.iconPath = new vscode.ThemeIcon(anomaly ? 'warning' :
            current ? 'target' : included ? 'check' : 'file-text');
        item.tooltip = [node.projectPath, node.title ?? '', node.treeStatus].filter(Boolean).join('\n');
        item.command = { command: nodeCommand, title: 'Open original document',
            arguments: [node.projectPath] };
        return item;
    }

    dispose(): void { this.changes.dispose(); }
}

/** A single read-only virtual buffer for this session; no temporary model file. */
class ContextPreview implements vscode.TextDocumentContentProvider, vscode.Disposable {
    private readonly changes = new vscode.EventEmitter<vscode.Uri>();
    readonly onDidChange = this.changes.event;
    private text = '# DDTA: no current document context.\n';

    provideTextDocumentContent(): string { return this.text; }

    update(text: string): void {
        if (text === this.text) return;
        this.text = text;
        this.changes.fire(previewUri);
    }

    dispose(): void { this.changes.dispose(); }
}

/** Lifecycle adapter for the first authoring slice, with no graph logic. */
class ContextAuthoring implements vscode.Disposable {
    private readonly requests = new ContextViewRequests();
    private readonly tree = new DocumentTreeProvider();
    private readonly preview = new ContextPreview();
    private readonly textView: ContextTextView;
    private readonly visualization: ContextVisualization;
    private readonly view: vscode.TreeView<TreeDocument>;
    private readonly disposables: vscode.Disposable[] = [];
    private enabled = false;
    private anchor: Anchor | null = null;
    private pending: object | null = null;
    private disposed = false;
    private refreshTimer: ReturnType<typeof setTimeout> | undefined;
    private previewShown = false;
    private resolved: ContextView | null = null;
    private ready = false;
    private manual: ManualContextSelection | null = null;
    private activeAnchor: Anchor | null = null;
    private pinned = false;
    private readonly storageKey: string;
    private storageTail: Promise<void> = Promise.resolve();

    constructor(private readonly root: string,
        private readonly port: Pick<ViewPort, 'request'>,
        watcher: vscode.FileSystemWatcher,
        private readonly storage: vscode.Memento, extensionUri: vscode.Uri) {
        this.storageKey = 'ddta.contextPin:' + path.resolve(root);
        this.textView = new ContextTextView(port);
        this.visualization = new ContextVisualization(port, storage, root, extensionUri);
        this.view = vscode.window.createTreeView(treeId, {
            treeDataProvider: this.tree, manageCheckboxStateManually: true,
        });
        this.disposables.push(this.view, this.tree, this.preview, this.textView, this.visualization,
            vscode.workspace.registerTextDocumentContentProvider(scheme, this.preview),
            vscode.commands.registerCommand(commandId, () => this.activate()),
            vscode.commands.registerCommand(nodeCommand, (projectPath: string) => this.openNode(projectPath)),
            this.view.onDidChangeCheckboxState(event => {
                void this.changeSelection(event.items.map<ContextSelectionAction>(([document, state]) => ({
                    kind: 'node', path: document.projectPath,
                    included: state === vscode.TreeItemCheckboxState.Checked,
                })));
            }),
            vscode.commands.registerCommand(includeBranchCommand, (node: TreeDocument) =>
                this.changeBranch(node, true)),
            vscode.commands.registerCommand(excludeBranchCommand, (node: TreeDocument) =>
                this.changeBranch(node, false)),
            vscode.commands.registerCommand(selectAllCommand, () =>
                this.changeSelection([{kind: 'all'}])),
            vscode.commands.registerCommand(clearCommand, () =>
                this.changeSelection([{kind: 'clear'}])),
            vscode.commands.registerCommand(resetCommand, () => this.resetSelection()),
            vscode.commands.registerCommand(pinCommand, () => this.pinSelection()),
            vscode.commands.registerCommand(unpinCommand, () => this.unpinSelection()),
            vscode.commands.registerCommand('ddta.openContextVisualization', () => this.openVisualization()),
            vscode.commands.registerCommand('ddta.chooseVisualizationPreset', () => this.openVisualizationChoice()),
            vscode.commands.registerCommand('ddta.openVisualizationReference', () => this.openVisualizationReference()),
            vscode.commands.registerCommand(openTextCommand, () => this.openText()),
            vscode.commands.registerCommand(filterTextCommand, () => this.textView.chooseSections()),
            vscode.commands.registerCommand(resetTextCommand, () => this.textView.resetSections()),
            vscode.commands.registerCommand(toggleTextLayoutCommand, () => this.textView.toggleLayout()),
            vscode.window.onDidChangeActiveTextEditor(editor => { void this.follow(editor); }),
            vscode.workspace.onDidChangeTextDocument(event => {
                if (event.contentChanges.length && this.relative(event.document.uri) !== null) {
                    this.scheduleRefresh('Sources changed.');
                }
            }),
            watcher.onDidChange(() => this.scheduleRefresh('Saved sources changed.')),
            watcher.onDidCreate(() => this.scheduleRefresh('Project sources changed.')),
            watcher.onDidDelete(() => this.scheduleRefresh('Project sources changed.')));
    }

    private relative(uri: vscode.Uri): string | null {
        if (uri.scheme !== 'file') return null;
        const relative = path.relative(this.root, uri.fsPath);
        if (!relative || path.isAbsolute(relative) || relative === '..' ||
            relative.startsWith('..' + path.sep)) return null;
        return relative.split(path.sep).join('/');
    }

    private status(message: string): void {
        this.view.message = message;
        this.preview.update('# DDTA: ' + message.replace(/[\r\n]+/g, ' ') + '\n');
    }

    /** Cancel delayed work before changing the anchor or starting a request. */
    private cancelRefresh(): void {
        if (this.refreshTimer !== undefined) {
            clearTimeout(this.refreshTimer);
            this.refreshTimer = undefined;
        }
    }

    private invalidate(message: string): void {
        if (!this.enabled || this.disposed) return;
        this.cancelRefresh();
        this.requests.invalidate();
        this.pending = null;
        this.ready = false;
        this.textView.invalidate(message);
        this.visualization.invalidate(message);
        // Preserve the last resolved selection while output is invalidated.
        // The view message explicitly distinguishes a pending result.
        this.status(message);
    }

    /** Invalidate immediately and coalesce editor/file changes (DOC05-F05). */
    private scheduleRefresh(message: string): void {
        if (!this.enabled || this.disposed) return;
        const configured = vscode.workspace.getConfiguration('ddta')
            .get<number>('contextRefreshDelayMs', defaultRefreshDelayMs);
        const delay = Number.isInteger(configured) && configured >= minRefreshDelayMs &&
            configured <= maxRefreshDelayMs ? configured : defaultRefreshDelayMs;
        this.invalidate(message + ' Waiting to refresh automatically…');
        const anchor = this.anchor;
        // A non-document view still needs its catalogue refreshed after file changes.
        this.refreshTimer = setTimeout(() => {
            this.refreshTimer = undefined;
            if (this.disposed || !this.enabled || this.anchor !== anchor) return;
            if (anchor || this.pinned) {
                void this.refresh(anchor, !this.previewShown);
            } else {
                void this.catalogue();
            }
        }, delay);
    }

    private async openVisualization(): Promise<void> {
        if (!this.enabled) await this.activate();
        if (!this.disposed) await this.visualization.open();
    }

    private async openVisualizationChoice(): Promise<void> {
        if (!this.enabled) await this.activate();
        if (!this.disposed) await this.visualization.choosePreset();
    }

    private async openVisualizationReference(): Promise<void> {
        if (!this.enabled) await this.activate();
        if (!this.disposed) await this.visualization.openReference();
    }

    pauseVisualization(): void { this.visualization.pause(); }
    reloadVisualization(): Promise<void> { return this.visualization.reload(); }

    private async openText(): Promise<void> {
        if (!this.enabled) await this.activate();
        if (!this.disposed) await this.textView.open(this.ready ? this.resolved : null);
    }

    private async activate(): Promise<void> {
        if (this.disposed) return;
        const editor = vscode.window.activeTextEditor;
        if (!this.enabled) {
            const saved = this.storage.get<unknown>(this.storageKey);
            const pin = readPin(saved);
            if (pin) {
                this.pinned = true;
                this.manual = {basePaths: pin.paths, actions: []};
            } else if (saved !== undefined) {
                void vscode.window.showWarningMessage('DDTA: incompatible saved context pin ignored.');
            }
        }
        this.enabled = true;
        this.updateMode();
        this.cancelRefresh();
        await vscode.commands.executeCommand('setContext', 'ddta.contextAuthoringActive', true);
        // Keep the source editor in focus when the virtual document opens.
        await vscode.commands.executeCommand(treeId + '.focus');
        if (this.disposed) return;
        if (this.pinned) {
            this.observeEditor(editor);
            await this.refresh(null);
        } else if ((!editor || (editor.document.uri.scheme === scheme || isTextContextUri(editor.document.uri) || isVisualizationContextUri(editor.document.uri))) && this.anchor) {
            await this.refresh(this.anchor);
        } else {
            await this.follow(editor, true);
        }
    }

    private async showPreview(ticket: object): Promise<void> {
        if (this.disposed || this.pending !== ticket) return;
        if (vscode.window.visibleTextEditors.some(editor =>
            editor.document.uri.toString() === previewUri.toString())) {
            this.previewShown = true;
            return;
        }
        const document = await vscode.workspace.openTextDocument(previewUri);
        if (this.disposed || this.pending !== ticket) return;
        await vscode.window.showTextDocument(document, {
            viewColumn: vscode.ViewColumn.Beside, preserveFocus: true, preview: false,
        });
        this.previewShown = true;
    }

    /** Track the actual editor even while selection is pinned. */
    private observeEditor(editor: vscode.TextEditor | undefined): void {
        if (!editor || (editor.document.uri.scheme === scheme || isTextContextUri(editor.document.uri) || isVisualizationContextUri(editor.document.uri))) return;
        const projectPath = this.relative(editor.document.uri);
        this.activeAnchor = projectPath !== null && editor.document.languageId === 'markdown'
            ? {path: projectPath, column: editor.viewColumn ?? vscode.ViewColumn.One} : null;
        this.tree.setCurrent(this.activeAnchor?.path ?? null);
    }

    private async follow(editor: vscode.TextEditor | undefined, force = false): Promise<void> {
        if (!this.enabled || this.disposed || editor && (editor.document.uri.scheme === scheme || isTextContextUri(editor.document.uri) || isVisualizationContextUri(editor.document.uri))) return;
        // A tree focus can temporarily leave no active editor. It is not a new anchor.
        if (!editor && !force) return;
        this.observeEditor(editor);
        if (this.pinned) return; // Navigation changes only the current-node indicator.
        await this.followActive(force);
    }

    private async followActive(force = false, reveal = true): Promise<void> {
        const active = this.activeAnchor;
        if (!active) {
            this.anchor = null;
            this.resolved = null;
            this.manual = null;
            this.tree.update(null, null);
            this.invalidate('Open a document from the DDTA Documents tree.');
            if (force) await this.catalogue();
            return;
        }
        if (!force && this.anchor?.path === active.path) return;
        if (this.anchor?.path !== active.path) {
            this.resolved = null;
            this.manual = null;
            this.tree.update(null, null);
        }
        await this.refresh(active, reveal);
    }

    /** Persist only confirmed paths; serialize writes across rapid pin changes. */
    private persistPin(paths: readonly string[] | null): Promise<void> {
        const value: StoredPin | undefined = paths === null ? undefined :
            {contractVersion: 1, paths: [...paths]};
        this.storageTail = this.storageTail.then(async () => {
            if (JSON.stringify(this.storage.get(this.storageKey)) !== JSON.stringify(value)) {
                await this.storage.update(this.storageKey, value);
            }
        }).catch(error => {
            void vscode.window.showWarningMessage('DDTA: context pin persistence failed: ' + String(error));
        });
        return this.storageTail;
    }

    private updateMode(): void {
        this.view.description = this.pinned ? 'Pinned' : 'Follow active document';
        void vscode.commands.executeCommand('setContext', 'ddta.contextPinned', this.pinned);
    }

    private async pinSelection(): Promise<void> {
        if (!this.enabled || this.disposed || this.pinned) return;
        if (!this.resolved?.selection) {
            void vscode.window.showWarningMessage('DDTA: resolve a document selection before pinning.');
            return;
        }
        // Preserve the last resolved set and any ordered manual actions already queued.
        this.manual = this.manual ?? {basePaths: [...this.resolved.selection.paths], actions: []};
        this.pinned = true;
        this.updateMode();
        await this.refresh(null, false);
    }

    private async unpinSelection(): Promise<void> {
        if (!this.enabled || this.disposed || !this.pinned) return;
        this.pinned = false;
        this.manual = null;
        this.resolved = null;
        this.anchor = null;
        this.updateMode();
        this.tree.update(null, null);
        this.invalidate('Returning to the active document context…');
        const persisted = this.persistPin(null);
        // When the preview or tree has focus, use the last actual source editor.
        this.observeEditor(vscode.window.activeTextEditor);
        await this.followActive(true, false);
        await persisted;
    }

    private async catalogue(): Promise<void> {
        const ticket = {};
        this.pending = ticket;
        try {
            const context = await requestViewContext(this.port);
            if (this.pending !== ticket || this.disposed) return;
            this.tree.update(context, null);
            this.status('Open a document from the DDTA Documents tree.');
        } catch (error) {
            if (this.pending === ticket && !this.disposed) this.status(String(error));
        }
    }

    private async refresh(anchor: Anchor | null, reveal = true): Promise<void> {
        this.anchor = anchor;
        this.invalidate(anchor ? 'Loading context for ' + anchor.path + '…' :
            'Loading pinned context…');
        const ticket = {};
        this.pending = ticket;
        try {
            // Validate membership with the server, not with filename conventions.
            const known = anchor ? await requestViewContext(this.port) : null;
            if (this.pending !== ticket || this.disposed) return;
            if (anchor && known && !known.documents.some(row => row.projectPath === anchor.path)) {
                this.manual = null;
                this.resolved = null;
                this.tree.update(known, null);
                this.status('The active Markdown file is not an indexed DDTA document.');
                this.textView.invalidate('The active Markdown file is not an indexed DDTA document.');
                this.visualization.invalidate('The active Markdown file is not an indexed DDTA document.');
                return;
            }
            const result = await this.requests.refreshContext(this.port, anchor?.path ?? null, this.manual);
            if (this.pending !== ticket || this.disposed) return;
            if (!result) {
                this.status('Context changed while loading. Refresh the context.');
                this.textView.invalidate('Context changed while loading. Refresh the context.');
                this.visualization.invalidate('Context changed while loading. Refresh the context.');
                return;
            }
            await this.publish(result);
            if (reveal) await this.showPreview(ticket);
        } catch (error) {
            if (this.pending !== ticket || this.disposed) return;
            this.status('Context unavailable: ' + String(error));
            this.textView.invalidate('Context unavailable: ' + String(error));
            this.visualization.invalidate('Context unavailable: ' + String(error));
        }
    }

    /** Record ordered user actions without conflating them with opening a file. */
    private async changeSelection(actions: readonly ContextSelectionAction[]): Promise<void> {
        if (!this.enabled || this.disposed || (!this.anchor && !this.pinned) || !this.resolved || !actions.length) return;
        const observed = new Set(this.resolved.context.documents.map(row => row.projectPath));
        if (actions.some(action => 'path' in action && !observed.has(action.path))) return;
        const base = this.manual ?? {basePaths: this.resolved.selection?.paths ?? [], actions: []};
        this.manual = {basePaths: [...base.basePaths], actions: [...base.actions, ...actions]};
        await this.refresh(this.anchor, false);
    }

    private async changeBranch(node: TreeDocument | undefined, included: boolean): Promise<void> {
        if (node) await this.changeSelection([{kind: 'branch', path: node.projectPath, included}]);
    }

    private async resetSelection(): Promise<void> {
        if (!this.enabled || this.disposed) return;
        if (this.pinned) {
            await this.unpinSelection();
            return;
        }
        if (!this.anchor) return;
        this.manual = null;
        await this.refresh(this.anchor, false);
    }

    private async publish(result: ContextView): Promise<void> {
        const selected = result.selection;
        this.resolved = result;
        this.ready = true;
        void this.textView.refresh(result);
        if (selected?.mode === 'manual') {
            // Resolve pending branch operations only once on the current capture.
            this.manual = {basePaths: [...selected.paths], actions: []};
        }
        // Unresolved defaults remain visibly unselected, but explicit actions
        // remain available against observed nodes.
        this.tree.update(result.context, selected?.paths ?? []);
        const persisted = this.pinned && selected ? this.persistPin(selected.paths) : undefined;
        if (!selected) {
            const native = result.context.defaultContext;
            this.status(native?.status === 'unresolved'
                ? 'Default unresolved at ' + native.unresolvedPath
                : 'No default context for this document.');
            this.visualization.invalidate('No resolved context selection.');
            return;
        }
        const composition = result.composition;
        const removed = selected.removedPaths.length
            ? ' · removed paths: ' + selected.removedPaths.join(', ') : '';
        if (!composition || !composition.rdfComplete || composition.turtle === null) {
            this.status((result.compositionError
                ? 'Contextual Turtle unavailable: ' + result.compositionError
                : 'Selected RDF is incomplete. No contextual Turtle published.') + removed);
            this.visualization.invalidate('Selected RDF is incomplete. No graph published.');
            await persisted;
            return;
        }
        this.view.message = selected.paths.length + ' documents included · ' +
            composition.tripleCount + ' RDF assertions · revision ' + composition.revision +
            ' · ' + selected.mode + removed;
        this.preview.update(composition.turtle);
        void this.visualization.refresh({mediaType: 'text/turtle', content: composition.turtle,
            revision: composition.token + ':' + composition.revision, baseIri: null});
        await persisted;
    }

    private async openNode(projectPath: string): Promise<void> {
        if (!this.enabled || this.disposed) return;
        try {
            // Even a stale tree permits only path navigation after fresh membership check.
            const context = await requestViewContext(this.port);
            const row = context.documents.find(item => item.projectPath === projectPath);
            if (!row) throw new Error('Document no longer indexed. Refresh the context.');
            const uri = vscode.Uri.parse(row.uri);
            if (this.relative(uri) !== projectPath) throw new Error('Unexpected source URI.');
            const document = await vscode.workspace.openTextDocument(uri);
            const editor = await vscode.window.showTextDocument(document, {
                viewColumn: this.activeAnchor?.column ?? vscode.ViewColumn.One, preview: false,
            });
            await this.follow(editor);
        } catch (error) {
            void vscode.window.showErrorMessage('DDTA: ' + String(error));
        }
    }

    dispose(): void {
        if (this.disposed) return;
        this.disposed = true;
        this.cancelRefresh();
        this.requests.invalidate();
        this.pending = null;
        for (const item of this.disposables) item.dispose();
    }
}

/** Register the first context view on the existing LanguageClient and watcher. */
export function registerContextAuthoring(context: vscode.ExtensionContext, service: LanguageClient,
    root: string, watcher: vscode.FileSystemWatcher): ContextAuthoring {
    const authoring = new ContextAuthoring(root,
        {request: <T>(method: string, params: object) => service.sendRequest<T>(method, params)},
        watcher, context.workspaceState, context.extensionUri);
    context.subscriptions.push(authoring);
    return authoring;
}
