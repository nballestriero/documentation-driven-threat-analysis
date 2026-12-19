/** Transport and interaction policy for read-only native DDTA document views. */
import type { Choice } from './authoring_flow';

export const VIEW_CONTRACT_VERSION = 1;

export interface ViewHeader {
    contractVersion: typeof VIEW_CONTRACT_VERSION;
    token: string;
    revision: number;
    scope: 'complete' | 'partial';
    coverageComplete: boolean;
    unresolvedIdentityPaths: string[];
}

export interface DocumentChoice {
    projectPath: string;
    uri: string;
    identifier: string | null;
    category: string | null;
    title: string | null;
    projectDocument: boolean;
}

export interface TreeDocument extends DocumentChoice {
    parentPath: string | null;
    treeStatus: 'root' | 'attached' | 'project-document' | 'identity-unresolved' |
        'parent-unresolved' | 'hierarchy-cycle';
    parentChecks: Edge[];
    bufferVersion: number | null;
}

export interface DefaultContext {
    anchorPath: string;
    status: 'ready' | 'unresolved' | 'not-applicable';
    unresolvedPath: string | null;
    paths: string[];
}

export interface ViewContext extends ViewHeader {
    documents: TreeDocument[];
    cycles: string[][];
    defaultContext: DefaultContext | null;
    categories: string[];
    perspectives: string[];
    excludedPaths: string[];
    modelSources: string[];
}

interface WalkRequest {
    seeds: string[];
    direction: string;
    maxDepth: number | null;
}

export interface SelectionRequest {
    paths: string[];
    branches: string[];
    walks: WalkRequest[];
    categories: string[] | null;
    includeProjectDocument: boolean;
    perspective: string | null;
}

interface SourcePosition { line: number; character: number; }
interface SourceRange { start: SourcePosition; end: SourcePosition; }

interface Edge {
    source: string;
    kind: string;
    targetId: string;
    target: string | null;
    status: string;
    parentCategory: string;
    selfReference: string;
    itemIndex: number | null;
    range: SourceRange;
}

interface Walk extends WalkRequest {
    visits: {projectPath: string; depth: number}[];
    boundary: string[];
    traversed: Edge[];
    blocked: Edge[];
}

interface SelectionItem extends DocumentChoice {
    included: boolean;
    role: string | null;
    nature: string | null;
    exclusion: string | null;
    baseExclusion: string | null;
    explicit: boolean;
    walkContributions: {walkIndex: number; depth: number}[];
    contextFor: string[];
}

interface Selection {
    perspective: string | null;
    items: SelectionItem[];
    walks: Walk[];
    contextWalks: Walk[];
}

interface Source {
    projectPath: string;
    uri: string;
    role: string;
    status: string;
    error: string | null;
    bufferVersion: number | null;
}

interface Origin {
    projectPath: string;
    tripleCount: number;
    regions: SourceRange[];
}

interface AssertionOrigin {
    terms: [string, string, string];
    origins: {
        projectPath: string;
        bufferVersion: number | null;
        region: SourceRange;
        occurrences: {subject: SourceRange; predicate: SourceRange; object: SourceRange}[];
    }[];
}

export interface Composition extends ViewHeader {
    mode: 'documents' | 'project';
    selection: Selection | null;
    sources: Source[];
    rdfComplete: boolean;
    availableTripleCount: number;
    requiresPartialConfirmation: boolean;
    query: string | null;
    turtle: string | null;
    tripleCount: number | null;
    origins: Origin[];
    assertionOrigins: AssertionOrigin[];
}

export type ViewResult =
    {kind: 'selection'; result: ViewHeader & Selection} |
    {kind: 'composition'; result: Composition};

export interface ViewPort {
    request<T>(method: string, params: object): Promise<T>;
    pick(choices: Choice[], prompt: string): Promise<string | undefined>;
    pickMany(choices: Choice[], prompt: string): Promise<string[] | undefined>;
    input(prompt: string): Promise<string | undefined>;
    confirmPartial(result: Composition): Promise<boolean>;
    confirmStaleSource(projectPath: string): Promise<boolean>;
}

const choice = (key: string, label: string, description?: string,
    detail?: string): Choice => ({key, label, description, detail});

const directions = [
    choice('ancestors', 'Ancestors (parent)'),
    choice('descendants', 'Descendants (parent)'),
    choice('dependencies', 'Dependencies (dependsOn)'),
    choice('dependents', 'Dependents (dependsOn)'),
];

/** Obtain explicit selection choices, leaving all graph semantics to Python. */
async function selection(port: ViewPort, context: ViewContext): Promise<SelectionRequest | undefined> {
    const paths = await port.pickMany(context.documents.map(d =>
        choice(d.projectPath, d.identifier ?? d.projectPath, d.projectPath,
            d.title ?? (d.projectDocument ? 'Project document' : d.category ?? 'Unresolved category'))),
    'Select documents (the same paths seed any requested walks)');
    if (paths === undefined) return undefined;
    const selected = paths.length ? await port.pickMany(directions,
        'Optional navigation directions (empty = direct selection only)') : [];
    if (selected === undefined) return undefined;
    const walks: WalkRequest[] = [];
    for (const direction of selected) {
        const depth = await port.input(direction + ': maximum depth (empty = unlimited, 0 = seeds only)');
        if (depth === undefined) return undefined;
        if (depth !== '' && (!/^\d+$/.test(depth) || !Number.isSafeInteger(Number(depth)))) {
            throw new Error('Maximum depth must be a nonnegative safe integer or empty.');
        }
        walks.push({seeds: paths, direction, maxDepth: depth === '' ? null : Number(depth)});
    }
    const filter = await port.pick([choice('all', 'All categories'),
        choice('filter', 'Filter by category')], 'Apply after navigation');
    if (filter === undefined) return undefined;
    const categories = filter === 'all' ? null :
        await port.pickMany(context.categories.map(c => choice(c, c)), 'Include these categories');
    if (categories === undefined) return undefined;
    const perspective = await port.pick([choice('none', 'No perspective (direct selection)'),
        ...context.perspectives.map(p => choice('perspective:' + p, p))],
    'Choose a declared document perspective');
    if (perspective === undefined) return undefined;
    return {paths, branches: [], walks, categories, includeProjectDocument: true,
        perspective: perspective === 'none' ? null : perspective.slice('perspective:'.length)};
}

/** Reject a mismatched producer before interpreting its payload. DOC05-D01. */
function checkContract(result: ViewHeader): void {
    if (result.contractVersion !== VIEW_CONTRACT_VERSION) {
        throw new Error('Unsupported document view contract version.');
    }
}

function sameCapture(expected: ViewHeader, result: ViewHeader): boolean {
    checkContract(result);
    return expected.token === result.token && expected.revision === result.revision;
}

function requireCapture(expected: ViewHeader, result: ViewHeader): void {
    if (!sameCapture(expected, result)) {
        throw new Error('Document view context changed; repeat selection.');
    }
}

/** Acquire an indexed logical forest and optional native default from Python. */
export async function requestViewContext(port: Pick<ViewPort, 'request'>,
    anchorPath: string | null = null): Promise<ViewContext> {
    const result = await port.request<ViewContext>('ddta/documentationViewContext',
        {contractVersion: VIEW_CONTRACT_VERSION, anchorPath});
    checkContract(result);
    return result;
}

/** Compose exact selected paths/branches on the captured token. No implicit partial RDF. */
async function requestComposition(port: Pick<ViewPort, 'request'>, context: ViewContext,
    mode: string, selected: SelectionRequest | null, query: string | null,
    allowPartial = false): Promise<Composition> {
    const result = await port.request<Composition>('ddta/documentationComposition',
        {contractVersion: VIEW_CONTRACT_VERSION, token: context.token,
            mode, selection: selected, query, allowPartial});
    requireCapture(context, result);
    return result;
}

export interface TextSection {
    title: string | null;
    text: string;
    closingFence: string | null;
    range: SourceRange;
}
export interface TextDocument extends DocumentChoice {
    heading: string | null;
    bufferVersion: number | null;
    sections: TextSection[];
}
export interface TextComposition extends ViewHeader {
    documents: TextDocument[];
}

/** Request text independently of RDF on the same captured exact selection. */
export async function requestTextComposition(port: Pick<ViewPort, 'request'>,
    context: ViewContext, selected: ContextDocumentSelection): Promise<TextComposition> {
    const result = await port.request<TextComposition>('ddta/documentationTextComposition', {
        contractVersion: VIEW_CONTRACT_VERSION, token: context.token, paths: [...selected.paths],
    });
    requireCapture(context, result);
    const expected = new Set(selected.paths);
    const observed = new Map(context.documents.map(row => [row.projectPath, row.uri]));
    const paths = new Set(result.documents.map(row => row.projectPath));
    if (paths.size !== result.documents.length || paths.size !== expected.size ||
        result.documents.some(row => !expected.has(row.projectPath) ||
            observed.get(row.projectPath) !== row.uri)) {
        throw new Error('Native text composition returned a different document selection.');
    }
    const current = await requestViewContext(port);
    requireCapture(context, current);
    return result;
}

/** One interactive action, independent of the output view. DOC05-F04. */
export type ContextSelectionAction =
    {kind: 'node' | 'branch'; path: string; included: boolean} |
    {kind: 'all' | 'clear'};

/** Immutable manual intent: exact base paths plus not-yet-resolved actions. */
export interface ManualContextSelection {
    readonly basePaths: readonly string[];
    readonly actions: readonly ContextSelectionAction[];
}

/** Resolved document selection shared by independent output composers. */
export interface ContextDocumentSelection {
    readonly mode: 'default' | 'manual';
    readonly paths: readonly string[];
    readonly removedPaths: readonly string[];
}

export interface ContextView {
    context: ViewContext;
    selection: ContextDocumentSelection | null;
    composition: Composition | null;
    compositionError?: string;
}

function exactSelection(paths: readonly string[], includeProjectDocument: boolean,
    branches: string[] = []): SelectionRequest {
    return {paths: [...paths], branches, walks: [], categories: null,
        includeProjectDocument, perspective: null};
}

/** Expand a branch on the captured server forest, never from UI hierarchy. */
async function branchPaths(port: Pick<ViewPort, 'request'>, context: ViewContext,
    path: string): Promise<string[]> {
    const result = await port.request<ViewHeader & Selection>(
        'ddta/documentationSelection', {contractVersion: VIEW_CONTRACT_VERSION,
            token: context.token, selection: exactSelection([], true, [path])});
    requireCapture(context, result);
    return result.items.filter(item => item.included).map(item => item.projectPath);
}

/** Resolve one immutable manual intent on a fresh native context. */
async function resolveContextSelection(port: Pick<ViewPort, 'request'>,
    context: ViewContext, intent: ManualContextSelection | null,
    isCurrent: () => boolean): Promise<ContextDocumentSelection | null | undefined> {
    if (intent === null) {
        const selected = context.defaultContext;
        return selected?.status === 'ready'
            ? {mode: 'default', paths: [...selected.paths], removedPaths: []} : null;
    }
    const observed = new Set(context.documents.map(row => row.projectPath));
    const removed = new Set(intent.basePaths.filter(path => !observed.has(path)));
    const paths = new Set(intent.basePaths.filter(path => observed.has(path)));
    for (const action of intent.actions) {
        if (!isCurrent()) return undefined;
        if (action.kind === 'all') {
            for (const path of observed) paths.add(path);
        } else if (action.kind === 'clear') {
            paths.clear();
        } else if ('path' in action) {
            if (!observed.has(action.path)) {
                removed.add(action.path);
                continue;
            }
            const affected = action.kind === 'node' ? [action.path] :
                await branchPaths(port, context, action.path);
            if (!isCurrent()) return undefined;
            for (const path of affected) {
                if (!observed.has(path)) throw new Error('Unobserved branch member.');
                if (action.included) paths.add(path);
                else paths.delete(path);
            }
        }
    }
    return {mode: 'manual', paths: [...paths].sort(), removedPaths: [...removed].sort()};
}

/** Latest-request guard for the interactive view (DOC05-D02).
 *
 * An edit/anchor/selection change known to the consumer invalidates its
 * generation synchronously. An old asynchronous response cannot replace
 * the newly requested context. No editor or graph logic lives here.
 */
export class ContextViewRequests {
    private generation = 0;

    invalidate(): void {
        this.generation++;
    }

    async refreshContext(port: Pick<ViewPort, 'request'>,
        anchorPath: string | null,
        intent: ManualContextSelection | null = null): Promise<ContextView | undefined> {
        const generation = ++this.generation;
        const isCurrent = () => generation === this.generation;
        try {
            const context = await requestViewContext(port, anchorPath);
            if (!isCurrent()) return undefined;
            const native = context.defaultContext;
            // A pinned exact selection is independent of every document anchor.
            if (anchorPath === null) {
                if (native !== null || intent === null) {
                    throw new Error('An anchorless context requires explicit selection.');
                }
            } else if (!native || native.anchorPath !== anchorPath) {
                throw new Error('Expected the requested default context.');
            }
            const selected = await resolveContextSelection(port, context, intent, isCurrent);
            if (!isCurrent() || selected === undefined) return undefined;
            let composition: Composition | null = null;
            let compositionError: string | undefined;
            if (selected !== null) {
                try {
                    composition = await requestComposition(port, context, 'documents',
                        exactSelection(selected.paths, selected.mode === 'manual'), null);
                } catch (error) {
                    // A failed RDF renderer cannot invalidate an otherwise current selection.
                    compositionError = String(error);
                }
                if (!isCurrent()) return undefined;
            }
            if (selected !== null && composition !== null) {
                const actual = composition.selection?.items.filter(item => item.included)
                    .map(item => item.projectPath);
                if (!actual || actual.length !== selected.paths.length ||
                    new Set(actual).size !== actual.length ||
                    actual.some(path => !selected.paths.includes(path))) {
                    throw new Error('Native composition returned a different document selection.');
                }
            }
            const current = await requestViewContext(port);
            if (!isCurrent() || !sameCapture(context, current)) return undefined;
            return {context, selection: selected, composition, compositionError};
        } catch (error) {
            if (!isCurrent()) return undefined;
            throw error;
        }
    }
}

/** Run one read-only view interaction; cancellation never produces a preview. */
export async function runView(port: ViewPort, kind: ViewResult['kind']): Promise<ViewResult | undefined> {
    const context = await requestViewContext(port);
    const mode = kind === 'selection' ? 'documents' : await port.pick([
        choice('documents', 'Selected documents and perspective'),
        choice('project', 'All project model sources', context.modelSources.length + ' sources'),
    ], 'Choose RDF composition scope');
    if (mode === undefined) return undefined;
    const selected = mode === 'documents' ? await selection(port, context) : null;
    if (selected === undefined) return undefined;
    if (kind === 'selection') {
        const result = await port.request<ViewHeader & Selection>(
            'ddta/documentationSelection', {contractVersion: VIEW_CONTRACT_VERSION,
                token: context.token, selection: selected});
        requireCapture(context, result);
        requireCapture(context, await requestViewContext(port));
        return {kind, result};
    }
    const query = await port.input('Optional local SPARQL CONSTRUCT (one line; empty = full union)');
    if (query === undefined) return undefined;
    const normalized = query.trim() ? query : null;
    let result = await requestComposition(port, context, mode, selected, normalized);
    if (result.requiresPartialConfirmation) {
        if (!await port.confirmPartial(result)) return undefined;
        result = await requestComposition(port, context, mode, selected, normalized, true);
    }
    if (result.requiresPartialConfirmation || result.turtle === null || result.tripleCount === null) {
        throw new Error('No Turtle view returned for the requested composition.');
    }
    requireCapture(context, await requestViewContext(port));
    return {kind, result};
}

function rows(view: ViewResult): SelectionItem[] {
    return view.kind === 'selection' ? view.result.items : view.result.selection?.items ?? [];
}

/** Offer source links from the native view, including excluded candidates. */
export function sourceChoices(view: ViewResult): Choice[] {
    const result = new Map<string, Choice>();
    for (const item of rows(view)) {
        result.set(item.projectPath, choice(item.uri, item.identifier ?? item.projectPath,
            item.projectPath, item.role ?? ('Excluded: ' + item.exclusion)));
    }
    if (view.kind === 'composition') {
        for (const source of view.result.sources) {
            const origin = view.result.origins.find(o => o.projectPath === source.projectPath);
            result.set(source.projectPath, choice(source.uri, source.projectPath,
                source.status + ' / ' + source.role,
                (origin?.tripleCount ?? 0) + ' retained assertions from source'));
        }
    }
    return [...result.values()];
}

/** Open current sources, not stale coordinates, after explicit acknowledgement. */
export async function chooseViewSource(port: ViewPort, view: ViewResult): Promise<string | undefined> {
    checkContract(view.result);
    const candidates = sourceChoices(view);
    if (!candidates.length) return undefined;
    const uri = await port.pick(candidates, 'Open original source (not the generated view)');
    if (uri === undefined) return undefined;
    if (!candidates.some(c => c.key === uri)) throw new Error('Unknown view source.');
    const current = await requestViewContext(port);
    if (current.token !== view.result.token) {
        // Opening a source can itself advance the Workspace revision. Permit
        // path-only navigation after a fresh membership check and explicit
        // acknowledgement; no captured position is applied to current text.
        const row = rows(view).find(item => item.uri === uri);
        const source = view.kind === 'composition'
            ? view.result.sources.find(item => item.uri === uri) : undefined;
        const projectPath = source?.projectPath ?? row?.projectPath;
        if (!projectPath || !(current.documents.some(d =>
            d.projectPath === projectPath && d.uri === uri) ||
            (source && current.modelSources.includes(projectPath)))) {
            throw new Error('View source is no longer observed; regenerate the view.');
        }
        if (!await port.confirmStaleSource(projectPath)) return undefined;
        // The confirmation may have been open while sources changed again.
        const confirmed = await requestViewContext(port);
        if (confirmed.token !== current.token) {
            throw new Error('Document view context changed again; repeat source selection.');
        }
    }
    return uri;
}

/** Plain-text evidence summary; no source text is interpreted as markup or links. */
export function summarizeView(view: ViewResult): string {
    const header = view.result;
    const lines = [
        'DDTA ' + (view.kind === 'selection' ? 'document selection' : 'Turtle composition'),
        'Captured Workspace revision: ' + header.revision + ' (not a live view)',
        'Declared scope: ' + header.scope,
        'Document identity coverage complete: ' + header.coverageComplete,
        'Not a certificate of project conformity or model closure.',
        'Open source: DDTA: Open View Source (from this preview).',
        '',
    ];
    if (header.unresolvedIdentityPaths.length) {
        lines.push('Unresolved identities:', ...header.unresolvedIdentityPaths.map(p => '  ' + p), '');
    }
    const selected = view.kind === 'selection' ? view.result : view.result.selection;
    if (selected) {
        lines.push('Perspective: ' + (selected.perspective ?? 'none'), 'Documents:');
        for (const item of selected.items) {
            lines.push('  ' + item.projectPath + ' | ' + (item.role ?? 'excluded') +
                ' | nature: ' + (item.nature ?? 'unresolved/not applied') +
                (item.exclusion ? ' | ' + item.exclusion : '') +
                (item.baseExclusion ? ' | base exclusion: ' + item.baseExclusion : '') +
                (item.explicit ? ' | explicit' : '') +
                (item.contextFor.length ? ' | context for: ' + item.contextFor.join(', ') : ''));
        }
        for (const [label, walks] of [['Requested walks', selected.walks],
            ['Perspective context walks', selected.contextWalks]] as const) {
            lines.push('', label + ':');
            for (const walk of walks) {
                lines.push('  ' + walk.direction + ' from ' + walk.seeds.join(', ') +
                    ' (depth ' + (walk.maxDepth ?? 'unlimited') + ')');
                for (const visit of walk.visits) {
                    lines.push('    ' + visit.projectPath + ' (' + visit.depth + ' hops)');
                }
                if (walk.boundary.length) lines.push('    Depth boundary: ' + walk.boundary.join(', '));
                for (const edge of walk.traversed) {
                    lines.push('    followed: ' + edge.source + ' ' + edge.kind + ' ' + edge.targetId);
                }
                for (const edge of walk.blocked) {
                    lines.push('    blocked: ' + edge.source + ' ' + edge.kind + ' ' + edge.targetId +
                        ' (' + edge.status + ', parent=' + edge.parentCategory +
                        ', self=' + edge.selfReference + ')');
                }
            }
        }
    }
    if (view.kind === 'composition') {
        const result = view.result;
        lines.push('', 'Composition mode: ' + result.mode,
            'RDF acquisition complete: ' + result.rdfComplete,
            'Available assertions: ' + result.availableTripleCount,
            'Retained assertions: ' + result.tripleCount,
            'Query: ' + (result.query ?? 'none'), '', 'RDF sources:');
        for (const source of result.sources) {
            const origin = result.origins.find(o => o.projectPath === source.projectPath);
            lines.push('  ' + source.projectPath + ' | ' + source.role + ' | ' + source.status +
                ' | retained: ' + (origin?.tripleCount ?? 0));
            if (source.error) lines.push('    ' + source.error);
            for (const region of origin?.regions ?? []) {
                lines.push('    Original region starts on line ' + (region.start.line + 1));
            }
        }
        if (!result.rdfComplete) lines.push('', 'PARTIAL RDF: incomplete sources did not contribute.');
        lines.push('', 'An assertion may originate from more than one source.');
    }
    return lines.join('\n') + '\n';
}
