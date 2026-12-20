/** VIS-INT01: view-local state and revision correlation, without VS Code APIs. */
import type { ViewPort } from './view_flow';

export interface TurtleSource {
    readonly mediaType: 'text/turtle';
    readonly content: string;
    readonly revision: string;
    readonly baseIri: null;
}
export interface Preset {
    id: string;
    name: string;
    description: string;
}
interface Menu {
    contractVersion: 1;
    defaultPreset: string;
    presets: Preset[];
}
interface RenderResult {
    schema: string;
    requestId: string;
    status: 'success' | 'error';
    revisions: {sourceToken: string | null};
    artifacts: {format: string; content: string}[];
    diagnostics: {severity: string; code: string; message: string}[];
}

function escapeLabel(value: string): string {
    return value.replace(/[\r\n]+/g, ' ').replace(/[\\`*_{}\[\]()#+.!<>|]/g, '\\$&');
}

/** Keep generated code inside its fence even when a label contains backticks. */
function fenced(language: string, value: string): string {
    let length = 3;
    for (const match of value.matchAll(/`+/g)) length = Math.max(length, match[0].length + 1);
    const fence = '`'.repeat(length);
    return fence + language + '\n' + value + '\n' + fence;
}

/** One latest-result consumer. No document paths, selection or refresh timer. */
export class VisualizationFlow {
    private source: TurtleSource | null = null;
    private active = false;
    private disposed = false;
    private serial = 0;
    private menuPromise: Promise<Menu> | null = null;
    private paused = false;

    constructor(private readonly port: Pick<ViewPort, 'request'>,
        private readonly publish: (markdown: string) => void,
        private selected: string | undefined) {}

    async menu(): Promise<Menu> {
        if (!this.menuPromise) {
            const promise = this.port.request<Menu>('ddta/visualizationPresets', {contractVersion: 1})
                .then(menu => {
                    if (menu.contractVersion !== 1 || !Array.isArray(menu.presets) ||
                        !menu.presets.every(p => typeof p.id === 'string' &&
                            typeof p.name === 'string' && typeof p.description === 'string') ||
                        new Set(menu.presets.map(p => p.id)).size !== menu.presets.length ||
                        !menu.presets.some(p => p.id === menu.defaultPreset)) {
                        throw new Error('Invalid visualization preset menu');
                    }
                    return menu;
                });
            this.menuPromise = promise;
            void promise.catch(() => {
                if (this.menuPromise === promise) this.menuPromise = null;
            });
        }
        return this.menuPromise;
    }

    private status(message: string): void {
        if (this.active && !this.disposed) this.publish('## DDTA Visualization\n\n' +
            escapeLabel(message) + '\n');
    }

    invalidate(message: string): void {
        this.source = null;
        this.serial++;
        this.status(message);
    }

    async refresh(source: TurtleSource): Promise<void> {
        this.source = source;
        await this.render();
    }

    async open(): Promise<void> {
        this.active = true;
        await this.render();
    }

    /** Invalidate pending render on knowledge reload, retaining only the Turtle. */
    pause(): void {
        this.paused = true;
        this.serial++;
        this.status('Reloading graphical knowledge…');
    }

    async reload(): Promise<void> {
        this.menuPromise = null;
        this.paused = false;
        await this.render();
    }

    current(menu: Menu): string {
        return menu.presets.some(p => p.id === this.selected) ? this.selected! : menu.defaultPreset;
    }

    async select(id: string): Promise<void> {
        const menu = await this.menu();
        if (!menu.presets.some(p => p.id === id)) throw new Error('Unknown visualization preset');
        this.selected = id;
        await this.render();
    }

    private async render(): Promise<void> {
        const ticket = ++this.serial;
        if (!this.active || this.disposed || this.paused) return;
        const source = this.source;
        if (!source) {
            this.status('Waiting for complete contextual Turtle.');
            return;
        }
        this.status('Rendering current Turtle…');
        const requestId = 'context-visualization-' + ticket;
        try {
            const menu = await this.menu();
            if (ticket !== this.serial || this.disposed) return;
            const presetId = this.current(menu);
            const preset = menu.presets.find(p => p.id === presetId)!;
            const result = await this.port.request<RenderResult>('ddta/visualize',
                {contractVersion: 1, requestId, source, presetId});
            if (ticket !== this.serial || this.disposed) return;
            if (result.schema !== 'ddta-visualization-result-v3' ||
                result.requestId !== requestId || result.revisions.sourceToken !== source.revision ||
                !Array.isArray(result.diagnostics) || !Array.isArray(result.artifacts)) {
                throw new Error('Uncorrelated visualization response');
            }
            const blocks = ['## ' + escapeLabel(preset.name)];
            if (result.status === 'success' && result.artifacts.length === 1 &&
                result.artifacts[0].format === 'mermaid' &&
                typeof result.artifacts[0].content === 'string') {
                blocks.push(fenced('mermaid', result.artifacts[0].content));
            } else {
                blocks.push('No graph published.');
            }
            if (result.diagnostics.length) {
                blocks.push('**Visualization diagnostics**', fenced('text',
                    result.diagnostics.map(d => d.severity + ' ' + d.code + ': ' + d.message).join('\n')));
            }
            this.publish(blocks.join('\n\n') + '\n');
        } catch (error) {
            if (ticket === this.serial) this.status('Visualization unavailable: ' + String(error));
        }
    }

    dispose(): void {
        this.disposed = true;
        this.source = null;
        this.serial++;
    }
}
