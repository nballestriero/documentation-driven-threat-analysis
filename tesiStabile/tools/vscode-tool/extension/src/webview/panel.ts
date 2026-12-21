/** VIS-INT02: controls in the webview. No access to documents or selection logic. */
import type { ModulePresentation, ViewPresentation } from '../visualization_state';
import type { VisualizationOutput } from '../visualization_flow';

declare function acquireVsCodeApi(): {postMessage(message: object): void};
const host = acquireVsCodeApi();
const get = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const frame = get<HTMLIFrameElement>('graph');
const workspace = get('workspace');
const modules = get('modules');
const tabs = get('tabs');
const input = get<HTMLInputElement>('filter');
const openGroups = new Set<string>();
let presentation: ViewPresentation | null = null;
let output: VisualizationOutput | null = null;
let category: 'classes' | 'properties' = 'classes';
let frameReady = false;
let bootstrapReady = false;
let assets: {script: string; style: string} | null = null;
let assetsSent = false;
let startupError = '';
let drawingTimer: ReturnType<typeof setTimeout> | undefined;
const startupTimeoutMs = 15_000;
const drawingTimeoutMs = 30_000;

function startRenderer(): void {
    if (!bootstrapReady || !assets || assetsSent) return;
    assetsSent = true;
    frame.contentWindow?.postMessage({kind: 'initRenderer', ...assets}, '*');
    assets = null;
}

function stopTimer(): void {
    if (drawingTimer !== undefined) clearTimeout(drawingTimer);
    drawingTimer = undefined;
}

function displayRenderingError(message: string): void {
    stopTimer();
    get('status').textContent = 'Errore grafico';
    get('graph-message').hidden = false;
    get('graph-message').textContent = message;
}

let initialized = false;

function button(text: string, action: () => void): HTMLButtonElement {
    const result = document.createElement('button');
    result.type = 'button'; result.textContent = text; result.addEventListener('click', action);
    return result;
}
function send(action: object): void {
    if (presentation) host.postMessage({kind: 'action', action: {tab: presentation.active, ...action}});
}
function toFrame(message: object): void {
    if (frameReady) frame.contentWindow?.postMessage(message, '*');
}
function checkbox(label: string, key: string, checked: boolean, enabled: boolean,
    title: string, onChange: (value: boolean) => void): HTMLLabelElement {
    const row = document.createElement('label');
    row.className = 'check';
    const control = document.createElement('input');
    control.type = 'checkbox'; control.checked = checked; control.disabled = !enabled;
    control.dataset.key = key; control.title = title;
    control.addEventListener('change', () => onChange(control.checked));
    const text = document.createElement('span'); text.textContent = label;
    row.title = title; row.append(control, text);
    return row;
}
function moduleGroup(module: ModulePresentation, query: string): HTMLElement {
    const section = document.createElement('section');
    section.className = 'module';
    const header = document.createElement('div'); header.className = 'module-header';
    const expanded = openGroups.has(module.id) || query !== '';
    const toggle = button(expanded ? '▾' : '▸', () => {
        if (openGroups.has(module.id)) openGroups.delete(module.id); else openGroups.add(module.id);
        drawModules();
    });
    toggle.className = 'toggle';
    toggle.setAttribute('aria-label', (expanded ? 'Collapse ' : 'Expand ') + module.id);
    toggle.setAttribute('aria-expanded', String(expanded));
    const check = checkbox(module.id.toUpperCase(), 'module:' + module.id, module.checked, true,
        module.hasGuide ? module.id : module.id + ' — nessuna guida grafica acquisita',
        checked => send({kind: 'module', id: module.id, checked}));
    const count = document.createElement('span'); count.className = 'count';
    count.textContent = (module.checked ? module[category].filter(t => t.checked).length : 0) +
        '/' + module[category].length;
    header.append(toggle, check, count); section.append(header);
    if (!module.hasGuide) {
        const note = document.createElement('div'); note.className = 'module-note';
        note.textContent = 'Guida grafica non acquisita'; section.append(note);
    }
    if (expanded) {
        const list = document.createElement('div'); list.className = 'term-list';
        for (const term of module[category]) {
            if (query && !(term.name + ' ' + term.iri).toLocaleLowerCase().includes(query)) continue;
            list.append(checkbox(term.name, category + ':' + module.id + ':' + term.iri, term.checked,
                term.editable && module.checked, term.reason || term.iri,
                checked => send({kind: 'term', field: category, iri: term.iri, checked})));
        }
        section.append(list);
    }
    return section;
}
function drawModules(): void {
    if (!presentation) return;
    const previousFocus = (document.activeElement as HTMLElement | null)?.dataset.key;
    const top = modules.scrollTop;
    const query = input.value.trim().toLocaleLowerCase();
    modules.replaceChildren(...presentation.modules.filter(m => !query ||
        m.id.toLocaleLowerCase().includes(query) ||
        m[category].some(t => (t.name + ' ' + t.iri).toLocaleLowerCase().includes(query)))
        .map(m => moduleGroup(m, query)));
    modules.scrollTop = top;
    if (previousFocus) {
        const match = [...modules.querySelectorAll<HTMLInputElement>('input')].find(x => x.dataset.key === previousFocus);
        match?.focus({preventScroll: true});
    }
    const selected = presentation.modules.filter(m => m.checked);
    const count = selected.reduce((n, m) => n + m[category].filter(t => t.checked).length, 0);
    get('counts').textContent = selected.length + '/' + presentation.modules.length +
        ' ontologie · ' + count + (category === 'classes' ? ' classi' : ' relazioni');
}
function drawView(view: ViewPresentation): void {
    presentation = view;
    if (!initialized) {
        if (view.modules.length) openGroups.add(view.modules[0].id);
        initialized = true;
    }
    tabs.replaceChildren(...view.tabs.map(t => {
        const result = button(t.name + (t.changed ? ' •' : ''), () => send({kind: 'select', id: t.id}));
        result.title = t.description;
        result.className = 'tab';
        result.setAttribute('aria-pressed', String(t.id === view.active));
        return result;
    }));
    get('view-name').textContent = view.tabs.find(t => t.id === view.active)?.name ?? 'DDTA Visualization';
    get('mode').textContent = view.projectionMode === 'functional-flow' ? 'Proiezione: flusso funzionale' : 'Proiezione: associazione';
    get('selection-error').textContent = view.selectionError ?? '';
    get<HTMLButtonElement>('reset').disabled = false;
    get<HTMLButtonElement>('copy').disabled = view.active === '@custom';
    drawModules();
}
function updateOutput(next: VisualizationOutput): void {
    if (output && next.generation < output.generation) return;
    output = next;
    stopTimer();
    const drawingStatus = frameReady ? 'Disegno in corso…' : 'Avvio renderer…';
    get('status').textContent = next.status === 'ready' ? drawingStatus :
        next.status === 'rendering' ? 'Aggiornamento…' : next.status === 'error' ? 'Non disponibile' : 'In attesa';
    get('graph-message').textContent = next.status === 'ready' ? drawingStatus : next.message;
    get('graph-message').hidden = false;
    get('diagnostics').hidden = !next.diagnostics.length;
    get('diagnostic-title').textContent = next.diagnostics.length + ' diagnostiche di visualizzazione';
    get('diagnostic-list').replaceChildren(...next.diagnostics.map(d => {
        const li = document.createElement('li');
        li.textContent = d.severity + ' ' + d.code + ': ' + d.message;
        return li;
    }));
    toFrame({kind: 'clear', generation: next.generation});
    if (next.status === 'ready' && next.mermaid !== null) {
        if (startupError && !frameReady) {
            displayRenderingError(startupError);
            return;
        }
        toFrame({kind: 'render', generation: next.generation, mermaid: next.mermaid});
        // Distinguish an unavailable renderer from an unfinished drawing.
        const readyAtRequest = frameReady;
        drawingTimer = setTimeout(() => {
            if (output?.generation !== next.generation) return;
            displayRenderingError(readyAtRequest
                ? 'Mermaid non ha completato il disegno entro 30 secondi. Prova Riferimento.'
                : 'Renderer non avviato entro 15 secondi (' +
                    (assetsSent ? 'inizializzazione Mermaid' : bootstrapReady ? 'caricamento risorse' : 'iframe non inizializzato') +
                    '). Prova Riferimento.');
        }, readyAtRequest ? drawingTimeoutMs : startupTimeoutMs);
    }
}

window.addEventListener('message', event => {
    const message = event.data;
    if (!message || typeof message !== 'object') return;
    if (event.source === frame.contentWindow) {
        // The isolated renderer cannot call any extension command.
        if (message.kind === 'bootstrapReady') {
            bootstrapReady = true;
            startRenderer();
        } else if (message.kind === 'rendererStartupError') {
            startupError = 'Avvio Mermaid: ' + String(message.error);
            if (output?.status === 'ready' && !frameReady) displayRenderingError(startupError);
        } else if (message.kind === 'rendererReady') {
            if (!frameReady) {
                frameReady = true;
                startupError = '';
                if (output) updateOutput(output);
            }
        } else if (message.kind === 'rendered' && output && message.generation === output.generation) {
            stopTimer();
            get('status').textContent = message.ok ? 'Aggiornato' : 'Errore grafico';
            get('graph-message').hidden = message.ok === true;
            if (!message.ok) get('graph-message').textContent = 'Mermaid: ' + String(message.error);
        } else if (message.kind === 'scale' && typeof message.scale === 'number') {
            get('scale').textContent = Math.round(message.scale * 100) + '%';
        }
        return;
    }
    // VS Code host messages are handled separately from sandbox messages.
    if (message.kind === 'rendererAssets' && typeof message.script === 'string' &&
        typeof message.style === 'string' && !assetsSent) {
        assets = {script: message.script, style: message.style};
        startRenderer();
    } else if (message.kind === 'rendererAssetsError') {
        startupError = 'Risorse Mermaid: ' + String(message.error);
        if (output?.status === 'ready' && !frameReady) displayRenderingError(startupError);
    } else if (message.kind === 'view' && message.view) drawView(message.view);
    else if (message.kind === 'output' && message.output) updateOutput(message.output);
});

for (const name of ['classes', 'properties'] as const) {
    get(name).addEventListener('click', () => {
        category = name;
        get('classes').setAttribute('aria-pressed', String(category === 'classes'));
        get('properties').setAttribute('aria-pressed', String(category === 'properties'));
        drawModules();
    });
}
input.addEventListener('input', drawModules);
get('reset').addEventListener('click', () => send({kind: 'reset'}));
get('copy').addEventListener('click', () => send({kind: 'copy'}));
get('reference').addEventListener('click', () => host.postMessage({kind: 'reference'}));
const collapse = (hidden: boolean) => {
    workspace.classList.toggle('collapsed', hidden);
    get('expand').hidden = !hidden;
};
get('collapse').addEventListener('click', () => collapse(true));
get('expand').addEventListener('click', () => collapse(false));
for (const [id, direction] of [['zoom-in', 'in'], ['zoom-out', 'out'], ['fit', 'fit']]) {
    get(id).addEventListener('click', () => toFrame({kind: 'zoom', direction}));
}
// A handshake covers either ordering of the host and isolated renderer scripts.
const hello = () => frame.contentWindow?.postMessage({kind: 'hello'}, '*');
frame.addEventListener('load', hello);
hello();
host.postMessage({kind: 'ready'});
