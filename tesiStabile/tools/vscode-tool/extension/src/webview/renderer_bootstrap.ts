/** VIS-INT02: initialize the opaque renderer without fetching webview resources. */
export function rendererBootstrap(): void {
    // The host reads only installed assets. The opaque frame has no network
    // access and cannot fetch VS Code's service-worker-backed local URIs.
    const nonce = (document.currentScript as HTMLScriptElement).nonce;
    let started = false;
    const report = (message: object) => window.parent.postMessage(message, '*');
    window.addEventListener('message', event => {
        if (event.source !== window.parent || !event.data) return;
        const value = event.data;
        if (value.kind === 'hello' && !started) {
            report({kind: 'bootstrapReady'});
        } else if (value.kind === 'initRenderer' && !started &&
            typeof value.script === 'string' && typeof value.style === 'string') {
            started = true;
            const onError = (error: ErrorEvent) =>
                report({kind: 'rendererStartupError', error: error.message || 'Renderer script failed.'});
            window.addEventListener('error', onError, {once: true});
            try {
                const style = document.createElement('style');
                style.textContent = value.style;
                document.head.append(style);
                const script = document.createElement('script');
                script.nonce = nonce;
                script.textContent = value.script;
                document.body.append(script);
            } catch (error) {
                report({kind: 'rendererStartupError', error: String(error)});
            } finally {
                // Script execution is synchronous; later drawing errors are
                // reported by renderer.ts with their generation identifier.
                window.removeEventListener('error', onError);
            }
        }
    });
    report({kind: 'bootstrapReady'});
}
