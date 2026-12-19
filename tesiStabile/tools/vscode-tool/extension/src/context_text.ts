/** Independent presentation of the contextual text selection (DOC05-F09). */
import * as vscode from 'vscode';
import { requestTextComposition } from './view_flow';
import type { ContextView, TextComposition, TextSection, ViewPort } from './view_flow';

const scheme = 'ddta-context-text';
const uri = vscode.Uri.parse(scheme + ':/Documentation.md');

export function isTextContextUri(value: vscode.Uri): boolean {
    return value.scheme === scheme;
}

/** Distinguish an observed title from an introductory region. */
function sectionKey(section: TextSection): string {
    return section.title === null ? 'intro' : 'section:' + section.title;
}

function sectionLabel(section: TextSection): string {
    return section.title === null ? 'Introduction / unsectioned text' : section.title;
}

/** Escape generated labels only; preserve the original Markdown body. */
function label(value: string): string {
    return value.replace(/[\r\n]+/g, ' ').replace(/[\\`*_{}\[\]()#+.!<>|]/g, '\\$&');
}

/** Link to an observed document within the sole DDTA workspace (VS-DOCS-44).
 * Markdown resolves root-relative paths internally. Do not dispatch a system
 * URI, change preview security, or interpret a source-provided command.
 */
function sourceLink(name: string, projectPath: string, sourceUri: string): string {
    const escaped = label(name);
    try {
        const source = new URL(sourceUri);
        const segments = projectPath.split('/');
        if (source.protocol !== 'file:' || source.search || source.hash ||
            segments.some(segment => !segment || segment === '.' || segment === '..' ||
                /[\\:\x00-\x1f]/.test(segment))) {
            return escaped;
        }
        const destination = '/' + segments.map(segment => encodeURIComponent(segment)
            .replace(/[!'()*]/g, character => '%' + character.charCodeAt(0).toString(16).toUpperCase())).join('/');
        return '[' + escaped + '](<' + destination + '>)';
    } catch {
        return escaped;
    }
}

type TextLayout = 'compact' | 'standard';

function configuredLayout(): TextLayout {
    return vscode.workspace.getConfiguration('ddta')
        .get<string>('composedDocumentationLayout', 'compact') === 'standard'
        ? 'standard' : 'compact';
}

/** Render the native text blocks without interpreting or reparsing Markdown. */
export function renderText(value: TextComposition, filter: ReadonlySet<string> | null,
    layout: TextLayout = 'compact'): string {
    const blocks: string[] = [];
    let visible = 0;
    for (const document of value.documents) {
        const sections = document.sections.filter(section =>
            filter === null || filter.has(sectionKey(section)));
        if (!sections.length && filter !== null) continue;
        visible++;
        const title = document.title ?? document.heading ?? document.projectPath;
        const name = document.identifier && document.identifier !== title
            ? document.identifier + ' — ' + title : title;
        if (layout === 'compact') {
            if (visible > 1) blocks.push('---');
            // A single short heading doubles as the link to the original document.
            blocks.push('### ' + sourceLink(name, document.projectPath, document.uri));
        } else {
            blocks.push('# ' + label(name), sourceLink('Source: ' + document.projectPath, document.projectPath, document.uri));
        }
        for (const section of sections) {
            if (section.title !== null) blocks.push(layout === 'compact'
                ? '**' + label(section.title) + '**' : '## ' + label(section.title));
            blocks.push(section.text);
            if (section.closingFence) {
                // A synthetic closing delimiter protects subsequent documents in the preview.
                blocks.push(section.closingFence, '> Unclosed code fence in the original source.');
            }
        }
    }
    const summary = layout === 'compact'
        ? '> Context only · ' + value.documents.length + ' selected / ' + visible + ' shown · r' + value.revision +
            (value.coverageComplete ? '' : ' · Index coverage incomplete') +
            (filter === null ? ' · All sections' : ' · Section filter active')
        : '> Selected documents: ' + value.documents.length +
        ' · Documents shown: ' + visible + ' · Revision: ' + value.revision +
        (value.coverageComplete ? '' : ' · Index coverage incomplete') +
        ' · ' + (filter === null ? 'All sections' : 'Section filter active') +
        '. Context selection, not a complete project specification.';
    return [summary, ...(blocks.length ? blocks : ['No matching document text.'])].join('\n\n') + '\n';
}

/** Reusable read-only virtual buffer and view-local section filter. */
export class ContextTextView implements vscode.Disposable, vscode.TextDocumentContentProvider {
    private readonly changes = new vscode.EventEmitter<vscode.Uri>();
    readonly onDidChange = this.changes.event;
    private readonly registration: vscode.Disposable;
    private readonly configuration: vscode.Disposable;
    private text = '# DDTA: no composed documentation.\n';
    private active = false;
    private disposed = false;
    private generation = 0;
    private capture: TextComposition | null = null;
    private filter: Set<string> | null = null;
    private layout: TextLayout = configuredLayout();

    constructor(private readonly port: Pick<ViewPort, 'request'>) {
        this.registration = vscode.workspace.registerTextDocumentContentProvider(scheme, this);
        this.configuration = vscode.workspace.onDidChangeConfiguration(event => {
            if (event.affectsConfiguration('ddta.composedDocumentationLayout')) {
                this.layout = configuredLayout();
                this.renderCapture();
            }
        });
    }

    provideTextDocumentContent(): string { return this.text; }

    private update(text: string): void {
        if (this.disposed || text === this.text) return;
        this.text = text;
        this.changes.fire(uri);
    }

    invalidate(message: string): void {
        this.generation++;
        this.capture = null;
        if (this.active) this.update('# DDTA: ' + message.replace(/[\r\n]+/g, ' ') + '\n');
    }

    /** Re-render only the captured text, without issuing any service request. */
    private renderCapture(): void {
        if (this.capture) this.update(renderText(this.capture, this.filter, this.layout));
    }

    /** Session-local choice; the configured preference remains unchanged. */
    toggleLayout(): void {
        this.layout = this.layout === 'compact' ? 'standard' : 'compact';
        this.renderCapture();
    }

    /** Fetch only when the text view has been explicitly opened. */
    async refresh(view: ContextView): Promise<void> {
        if (!this.active || this.disposed) return;
        this.invalidate('Loading composed documentation…');
        const generation = this.generation;
        if (!view.selection) {
            this.update('# DDTA: no resolved document selection.\n');
            return;
        }
        try {
            const result = await requestTextComposition(this.port, view.context, view.selection);
            if (this.disposed || generation !== this.generation) return;
            this.capture = result;
            this.renderCapture();
        } catch (error) {
            if (!this.disposed && generation === this.generation) {
                this.update('# DDTA: composed documentation unavailable: ' +
                    String(error).replace(/[\r\n]+/g, ' ') + '\n');
            }
        }
    }

    async open(view: ContextView | null): Promise<void> {
        if (this.disposed) return;
        this.active = true;
        if (view) await this.refresh(view);
        else this.invalidate('Waiting for current document selection…');
        if (this.disposed) return;
        const document = await vscode.workspace.openTextDocument(uri);
        if (this.disposed) return;
        try {
            // Lock the renderer to this virtual URI, not to the current source editor.
            // DDTA Follow/Pinned still controls the content published at that URI.
            await vscode.commands.executeCommand('markdown.showLockedPreviewToSide', document.uri);
        } catch {
            // The read-only Markdown source is still useful if preview is unavailable.
            await vscode.window.showTextDocument(document, {
                viewColumn: vscode.ViewColumn.Beside, preserveFocus: true, preview: false,
            });
        }
    }

    /** Titles are acquired from the native snapshot; no hardcoded category/section names. */
    async chooseSections(): Promise<void> {
        const capture = this.capture;
        if (!capture) {
            void vscode.window.showWarningMessage('DDTA: open composed documentation and wait for refresh.');
            return;
        }
        const options = new Map<string, {key: string; label: string; picked: boolean; description?: string}>();
        for (const document of capture.documents) {
            for (const section of document.sections) {
                const key = sectionKey(section);
                options.set(key, {key, label: sectionLabel(section),
                    description: section.title === null ? 'Outside H2 sections' : 'Observed section title',
                    picked: this.filter === null || this.filter.has(key)});
            }
        }
        const selected = await vscode.window.showQuickPick([...options.values()].sort((a, b) =>
            a.key < b.key ? -1 : a.key > b.key ? 1 : 0), {
            canPickMany: true, placeHolder: 'Choose sections for composed documentation only',
        });
        if (selected === undefined || this.disposed || this.capture !== capture) return;
        this.filter = selected.length === options.size ? null : new Set(selected.map(item => item.key));
        this.renderCapture();
    }

    resetSections(): void {
        this.filter = null;
        this.renderCapture();
    }

    dispose(): void {
        this.disposed = true;
        this.invalidate('');
        this.configuration.dispose();
        this.registration.dispose();
        this.changes.dispose();
    }
}
