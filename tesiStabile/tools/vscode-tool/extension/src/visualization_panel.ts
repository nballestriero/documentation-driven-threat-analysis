/** VIS-INT02: static shell and an isolated renderer inside the VS Code tab. */
import * as vscode from 'vscode';
import { randomBytes } from 'node:crypto';
import { rendererBootstrap } from './webview/renderer_bootstrap';

function attr(value: string): string {
    return value.replace(/&/g, '&amp;').replace(/"/g, '&quot;')
        .replace(/</g, '&lt;').replace(/>/g, '&gt;');
}

/** The graph receives only the generated artifact and zoom requests, never host commands. */
export function visualizationHtml(webview: vscode.Webview, extensionUri: vscode.Uri): string {
    const nonce = randomBytes(18).toString('base64');
    const resource = (...parts: string[]) =>
        attr(webview.asWebviewUri(vscode.Uri.joinPath(extensionUri, ...parts)).toString());
    const script = resource('out', 'webview', 'panel.js');
    const stylesheet = resource('media', 'visualization.css');
    // No remote scripts, connections, filesystem browsing, top navigation or popup capabilities.
    const csp = "default-src 'none'; script-src 'nonce-" + nonce + "'; style-src " + webview.cspSource +
        " 'unsafe-inline'; img-src data:; font-src data:; worker-src blob:; frame-src 'self'; " +
        "connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'";
    const inner = '<!doctype html><html lang="en"><head><meta charset="UTF-8">' +
        '<meta http-equiv="Content-Security-Policy" content="' + attr(csp) + '">' +
        '</head>' +
        '<body><main id="canvas" aria-label="Generated diagram"></main>' +
        '<script nonce="' + nonce + '">(' + rendererBootstrap.toString() + ')();</script></body></html>';
    return `<!doctype html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta http-equiv="Content-Security-Policy" content="${attr(csp)}">
<link rel="stylesheet" href="${stylesheet}">
<title>DDTA Visualization</title></head><body>
<header class="tabbar"><nav id="tabs" aria-label="Visualization views"></nav>
<button id="reference" type="button" title="Open the native Markdown reference preview">Riferimento</button></header>
<main id="workspace">
<aside id="selection" aria-label="Elementi visibili">
 <div class="section-title"><strong>Elementi visibili</strong><button id="collapse" type="button" title="Nascondi selezione" aria-label="Nascondi selezione">‹</button></div>
 <div class="section-tools"><div id="kinds" role="group" aria-label="Tipo di elemento">
  <button id="classes" type="button" aria-pressed="true">Classi</button>
  <button id="properties" type="button" aria-pressed="false">Relazioni</button></div>
  <input id="filter" type="search" placeholder="Filtra elementi…" aria-label="Filtra elementi"></div>
 <div id="modules" aria-label="Ontologie disponibili"></div>
 <div class="section-footer"><span id="counts"></span><span id="mode"></span><span id="selection-error" role="status"></span>
  <div class="actions"><button id="reset" type="button" disabled>Ripristina preset</button>
  <button id="copy" type="button" disabled>Copia in Personalizzata</button></div></div>
</aside>
<section id="graph-area" aria-label="Grafico">
 <div class="graph-toolbar">
  <button id="expand" type="button" hidden>› Elementi</button>
  <strong id="view-name">DDTA Visualization</strong><span id="status" role="status">Caricamento…</span>
  <div class="zoom" role="group" aria-label="Zoom grafico">
   <button id="zoom-out" type="button" aria-label="Zoom out">−</button>
   <button id="fit" type="button" title="Adatta al pannello">Adatta</button>
   <button id="zoom-in" type="button" aria-label="Zoom in">+</button>
   <span id="scale"></span></div>
 </div>
 <div id="canvas-wrap">
  <iframe id="graph" title="Grafico Mermaid isolato" sandbox="allow-scripts" srcdoc="${attr(inner)}"></iframe>
  <div id="graph-message" role="status">In attesa del Turtle contestuale…</div>
 </div>
 <details id="diagnostics" hidden><summary id="diagnostic-title"></summary><ul id="diagnostic-list"></ul></details>
</section>
</main><script nonce="${nonce}" src="${script}"></script></body></html>`;
}
