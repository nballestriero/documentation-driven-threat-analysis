/** Transport and interaction policy for read-only native DDTA document views. */
import { Choice } from './authoring_flow';

export interface ViewHeader {
    token: string;
    revision: number;
    scope: 'complete' | 'partial';
    coverageComplete: boolean;
    unresolvedIdentityPaths: string[];
}

interface DocumentChoice {
    projectPath: string;
    uri: string;
    identifier: string | null;
    category: string | null;
    title: string | null;
    projectDocument: boolean;
}

interface ViewContext extends ViewHeader {
    documents: DocumentChoice[];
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

interface SelectionRequest {
    paths: string[];
    walks: WalkRequest[];
    categories: string[] | null;
    includeProjectDocument: boolean;
    perspective: string | null;
}

interface Edge {
    source: string;
    kind: string;
    targetId: string;
    target: string | null;
    status: string;
    parentCategory: string;
    selfReference: string;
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
}

interface Origin {
    projectPath: string;
    tripleCount: number;
    regions: {start: {line: number}; end: {line: number}}[];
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
    return {paths, walks, categories, includeProjectDocument: true,
        perspective: perspective === 'none' ? null : perspective.slice('perspective:'.length)};
}

/** Run one read-only view interaction; cancellation never produces a preview. */
export async function runView(port: ViewPort, kind: ViewResult['kind']): Promise<ViewResult | undefined> {
    const context = await port.request<ViewContext>('ddta/documentationViewContext', {});
    const mode = kind === 'selection' ? 'documents' : await port.pick([
        choice('documents', 'Selected documents and perspective'),
        choice('project', 'All project model sources', context.modelSources.length + ' sources'),
    ], 'Choose RDF composition scope');
    if (mode === undefined) return undefined;
    const selected = mode === 'documents' ? await selection(port, context) : null;
    if (selected === undefined) return undefined;
    if (kind === 'selection') {
        return {kind, result: await port.request<ViewHeader & Selection>(
            'ddta/documentationSelection', {token: context.token, selection: selected})};
    }
    const query = await port.input('Optional local SPARQL CONSTRUCT (one line; empty = full union)');
    if (query === undefined) return undefined;
    const request = {token: context.token, mode, selection: selected,
        query: query.trim() ? query : null, allowPartial: false};
    let result = await port.request<Composition>('ddta/documentationComposition', request);
    if (result.requiresPartialConfirmation) {
        if (!await port.confirmPartial(result)) return undefined;
        result = await port.request<Composition>('ddta/documentationComposition',
            {...request, allowPartial: true});
    }
    if (result.requiresPartialConfirmation || result.turtle === null || result.tripleCount === null) {
        throw new Error('No Turtle view returned for the requested composition.');
    }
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
    const candidates = sourceChoices(view);
    if (!candidates.length) return undefined;
    const uri = await port.pick(candidates, 'Open original source (not the generated view)');
    if (uri === undefined) return undefined;
    if (!candidates.some(c => c.key === uri)) throw new Error('Unknown view source.');
    const current = await port.request<ViewContext>('ddta/documentationViewContext', {});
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
        const confirmed = await port.request<ViewContext>('ddta/documentationViewContext', {});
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
