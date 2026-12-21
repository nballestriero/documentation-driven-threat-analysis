/** VIS-INT02: one latest-result consumer, independent of VS Code. */
import type { ViewPort } from './view_flow';
import { readMenu, VisualizationState } from './visualization_state';
import type { StoredViews, ViewMenu, ViewPresentation } from './visualization_state';

export interface TurtleSource {
    readonly mediaType: 'text/turtle';
    readonly content: string;
    readonly revision: string;
    readonly baseIri: null;
}
export interface Diagnostic {severity: string; code: string; message: string}
interface RenderResult {
    schema: string; requestId: string; status: 'success' | 'error';
    revisions: {sourceToken: string | null; knowledge: string | null};
    artifacts: {format: string; content: string}[]; diagnostics: Diagnostic[];
}
export interface VisualizationOutput {
    generation: number;
    status: 'waiting' | 'rendering' | 'ready' | 'error';
    title: string;
    message: string;
    mermaid: string | null;
    diagnostics: Diagnostic[];
}
export interface VisualizationPresentation {
    view: (state: ViewPresentation) => void;
    output: (output: VisualizationOutput) => void;
    persist: (state: StoredViews) => void;
}

/** No document paths, selection or second document debounce. */
export class VisualizationFlow {
    private source: TurtleSource | null = null;
    private active = false;
    private disposed = false;
    private serial = 0;
    private menuPromise: Promise<ViewMenu> | null = null;
    private model: VisualizationState | null = null;
    private paused = false;
    private timer: ReturnType<typeof setTimeout> | undefined;
    private emptyMessage = 'Waiting for complete contextual Turtle.';

    constructor(private readonly port: Pick<ViewPort, 'request'>,
        private readonly present: VisualizationPresentation, private stored: unknown) {}

    async menu(): Promise<ViewMenu> {
        if (!this.menuPromise) {
            const promise = this.port.request<unknown>('ddta/visualizationViews', {contractVersion: 2})
                .then(readMenu);
            this.menuPromise = promise;
            void promise.then(menu => {
                if (this.menuPromise !== promise || this.disposed) return;
                this.model = new VisualizationState(menu, this.stored);
                this.present.view(this.model.presentation());
            }, () => {
                if (this.menuPromise === promise) this.menuPromise = null;
            });
        }
        return this.menuPromise;
    }

    private status(status: VisualizationOutput['status'], message: string, title = 'DDTA Visualization',
        mermaid: string | null = null, diagnostics: Diagnostic[] = []): void {
        if (this.active && !this.disposed) this.present.output({
            generation: this.serial, status, message, title, mermaid, diagnostics,
        });
    }

    private cancelTimer(): void {
        if (this.timer !== undefined) clearTimeout(this.timer);
        this.timer = undefined;
    }

    invalidate(message: string): void {
        this.cancelTimer();
        this.source = null;
        this.emptyMessage = message;
        this.serial++;
        this.status('waiting', message);
    }

    async refresh(source: TurtleSource): Promise<void> {
        this.source = source;
        this.cancelTimer();
        await this.render();
    }

    async open(): Promise<void> {
        this.active = true;
        if (this.model) this.present.view(this.model.presentation());
        await this.render();
    }

    close(): void {
        this.active = false;
        this.cancelTimer();
        this.serial++;
    }

    pause(): void {
        this.paused = true;
        this.cancelTimer();
        this.serial++;
        this.status('waiting', 'Reloading graphical knowledge…');
    }

    async reload(): Promise<void> {
        this.menuPromise = null;
        this.model = null;
        this.paused = false;
        await this.render();
    }

    current(): string | undefined { return this.model?.presentation().active; }

    /** Coalesce rapid checkbox actions, independently from the existing document debounce. */
    async action(action: unknown, immediate = false): Promise<boolean> {
        if (this.disposed || this.paused || !this.model?.apply(action)) return false;
        this.stored = this.model.saved();
        this.present.view(this.model.presentation());
        this.present.persist(this.stored as StoredViews);
        this.cancelTimer();
        this.serial++;
        this.status(this.source ? 'rendering' : 'waiting', this.source ? 'Updating view…' : this.emptyMessage);
        if (immediate) await this.render();
        else if (this.active) this.timer = setTimeout(() => {
            this.timer = undefined;
            void this.render();
        }, 120);
        return true;
    }

    private async render(): Promise<void> {
        const ticket = ++this.serial;
        if (!this.active || this.disposed || this.paused) return;
        const source = this.source;
        this.status(source ? 'rendering' : 'waiting', source ? 'Rendering current Turtle…' : this.emptyMessage);
        const requestId = 'context-visualization-' + ticket;
        try {
            const menu = await this.menu();
            if (ticket !== this.serial || this.disposed || this.paused) return;
            if (!source || !this.model) return;
            const state = this.model.presentation();
            const title = state.tabs.find(t => t.id === state.active)!.name;
            if (state.selectionError) throw new Error(state.selectionError);
            const result = await this.port.request<RenderResult>('ddta/visualize',
                {contractVersion: 2, requestId, source, knowledgeRevision: menu.knowledgeRevision,
                    configuration: this.model.configuration()});
            if (ticket !== this.serial || this.disposed) return;
            if (result.schema !== 'ddta-visualization-result-v3' ||
                result.requestId !== requestId || result.revisions.sourceToken !== source.revision ||
                result.revisions.knowledge !== menu.knowledgeRevision ||
                !Array.isArray(result.diagnostics) || !Array.isArray(result.artifacts)) {
                throw new Error('Uncorrelated visualization response');
            }
            if (result.status === 'success' && result.artifacts.length === 1 &&
                result.artifacts[0].format === 'mermaid' && typeof result.artifacts[0].content === 'string') {
                this.status('ready', 'Current Turtle', title, result.artifacts[0].content, result.diagnostics);
            } else {
                this.status('error', 'No Mermaid graph published.', title, null, result.diagnostics);
            }
        } catch (error) {
            if (ticket === this.serial) this.status('error', 'Visualization unavailable: ' + String(error));
        }
    }

    dispose(): void { this.close(); this.disposed = true; this.source = null; }
}
