/** VIS-INT02: Mermaid browser backend in a sandboxed, network-free frame. */
import mermaid from 'mermaid';
import elkLayouts from '@mermaid-js/layout-elk';

const canvas = document.getElementById('canvas')!;
// Generated labels include encoded SVG assets; the generic 50k limit is too small.
const maxDiagramCharacters = 1_000_000;
mermaid.registerLayoutLoaders(elkLayouts);
// HTML labels are required by the already approved renderer. Mermaid sanitizes
// them; the surrounding iframe denies same-origin access, network and navigation.
mermaid.initialize({startOnLoad: false, securityLevel: 'antiscript', theme: 'base',
    suppressErrorRendering: true, htmlLabels: true, maxTextSize: maxDiagramCharacters, maxEdges: 2000});
let latest = -1;
let pending: {generation: number; mermaid: string} | null = null;
let busy = false;
let drawing = 0;
let zoom = 1;

function report(message: object): void { window.parent.postMessage(message, '*'); }

function resize(): void {
    const svg = canvas.querySelector('svg');
    if (!svg) return;
    const width = svg.viewBox.baseVal.width;
    if (!width || !Number.isFinite(width)) return;
    const fit = Math.min(1, Math.max(1, canvas.clientWidth - 24) / width);
    svg.style.maxWidth = 'none';
    svg.style.width = Math.max(1, width * fit * zoom) + 'px';
    svg.style.height = 'auto';
    report({kind: 'scale', scale: fit * zoom});
}

async function drain(): Promise<void> {
    if (busy) return;
    busy = true;
    try {
        while (pending) {
            const job = pending;
            pending = null;
            // Mermaid uses detached temporary DOM internally. Only publish the latest artifact.
            const scratch = document.createElement('div');
            scratch.className = 'scratch';
            document.body.append(scratch);
            try {
                if (job.mermaid.length > maxDiagramCharacters) {
                    throw new Error('Artifact exceeds the local Mermaid display limit (' + maxDiagramCharacters + ' characters).');
                }
                const result = await mermaid.render('ddta-graph-' + (++drawing), job.mermaid, scratch);
                if (job.generation !== latest) continue;
                // Mermaid-generated SVG is the only markup insertion in this sandbox.
                canvas.innerHTML = result.svg;
                zoom = 1;
                resize();
                report({kind: 'rendered', generation: job.generation, ok: true});
            } catch (error) {
                if (job.generation === latest) {
                    canvas.replaceChildren();
                    report({kind: 'rendered', generation: job.generation, ok: false, error: String(error)});
                }
            } finally { scratch.remove(); }
        }
    } finally { busy = false; }
}

window.addEventListener('message', event => {
    if (event.source !== window.parent || !event.data || typeof event.data !== 'object') return;
    const value = event.data;
    if (value.kind === 'hello') { report({kind: 'rendererReady'}); return; }
    if ((value.kind === 'clear' || value.kind === 'render') && Number.isInteger(value.generation) &&
        value.generation >= latest) {
        latest = value.generation;
        if (value.kind === 'clear') { pending = null; canvas.replaceChildren(); }
        else if (typeof value.mermaid === 'string') {
            pending = {generation: latest, mermaid: value.mermaid};
            void drain();
        }
    } else if (value.kind === 'zoom') {
        if (value.direction === 'fit') zoom = 1;
        else if (value.direction === 'in') zoom = Math.min(20, zoom * 1.25);
        else if (value.direction === 'out') zoom = Math.max(0.25, zoom / 1.25);
        resize();
    }
});
// No link or Mermaid click callback is enabled in the diagram.
canvas.addEventListener('click', event => {
    if ((event.target as Element | null)?.closest?.('a')) event.preventDefault();
});
new ResizeObserver(resize).observe(canvas);
report({kind: 'rendererReady'});
