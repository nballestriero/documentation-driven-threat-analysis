/** VIS-INT02: workspace-local edits to declarative view configurations. */
export interface Filter { include: string[] | null; exclude: string[] }
export interface ClassFilter extends Filter { includeSubclasses: boolean; excludeSubclasses: boolean }
export interface View {
    schema: 'ddta-visualization-view-v2';
    visibleModules: string[] | null;
    classes: ClassFilter;
    properties: Filter;
    individuals: Filter;
    characterizations: Filter;
    focus: unknown;
    query: string | null;
    variants: Record<string, string>;
    specializationPolicy: 'strict';
    excludedElementPolicy: 'omit';
    validationPolicy: 'report';
    projectionMode: 'association' | 'functional-flow';
}
export interface Configuration { view: View; render: {format: string; options: Record<string, unknown>} }
export interface Term { iri: string; name: string; categories: string[]; editable: boolean; reason: string }
export interface OntologyModule {
    id: string; active: boolean; hasGuide: boolean; classes: Term[]; properties: Term[];
}
export interface Preset extends Configuration {
    id: string; name: string; description: string;
    classBounds: ClassFilter | null; selectionError: string | null;
}
export interface ViewMenu {
    contractVersion: 2; defaultPreset: string; knowledgeRevision: string;
    presets: Preset[]; modules: OntologyModule[];
}
type Changes = Partial<Pick<View, 'visibleModules' | 'classes' | 'properties'>>;
export const CUSTOM = '@custom';
export interface StoredViews {
    contractVersion: 1;
    active: string;
    overrides: Record<string, Changes>;
    custom: {base: string; changes: Changes};
}
export interface TermPresentation extends Term { checked: boolean }
export interface ModulePresentation extends Omit<OntologyModule, 'classes' | 'properties'> {
    checked: boolean; classes: TermPresentation[]; properties: TermPresentation[];
}
export interface ViewPresentation {
    active: string;
    tabs: {id: string; name: string; description: string; changed: boolean}[];
    modules: ModulePresentation[];
    projectionMode: string;
    unrestrictedModules: boolean;
    selectionError: string | null;
}

function record(value: unknown): value is Record<string, unknown> {
    return typeof value === 'object' && value !== null && !Array.isArray(value);
}
function strings(value: unknown): value is string[] {
    return Array.isArray(value) && value.every(item => typeof item === 'string') &&
        new Set(value).size === value.length;
}
function filter(value: unknown): value is Filter {
    return record(value) && (value.include === null || strings(value.include)) && strings(value.exclude);
}
function classFilter(value: unknown): value is ClassFilter {
    return filter(value) && record(value) && typeof value.includeSubclasses === 'boolean' &&
        typeof value.excludeSubclasses === 'boolean';
}
function changes(value: unknown): value is Changes {
    return record(value) && Object.keys(value).every(key => ['visibleModules','classes','properties'].includes(key)) &&
        (!Object.hasOwn(value, 'visibleModules') || value.visibleModules === null || strings(value.visibleModules)) &&
        (!Object.hasOwn(value, 'classes') || classFilter(value.classes) &&
            !value.classes.includeSubclasses && !value.classes.excludeSubclasses) &&
        (!Object.hasOwn(value, 'properties') || filter(value.properties));
}
function term(value: unknown): value is Term {
    return record(value) && typeof value.iri === 'string' && typeof value.name === 'string' &&
        strings(value.categories) && typeof value.editable === 'boolean' && typeof value.reason === 'string';
}

/** Reject malformed transport at the editor boundary; the service validates full view schemas. */
export function readMenu(value: unknown): ViewMenu {
    if (!record(value) || value.contractVersion !== 2 || typeof value.defaultPreset !== 'string' ||
        typeof value.knowledgeRevision !== 'string' || !Array.isArray(value.presets) ||
        !Array.isArray(value.modules) || !value.presets.every(p => record(p) &&
            typeof p.id === 'string' && p.id !== CUSTOM && typeof p.name === 'string' &&
            typeof p.description === 'string' && record(p.view) && p.view.schema === 'ddta-visualization-view-v2' &&
            (p.view.visibleModules === null || strings(p.view.visibleModules)) &&
            classFilter(p.view.classes) && filter(p.view.properties) && record(p.render) &&
            typeof p.render.format === 'string' && record(p.render.options) &&
            (p.classBounds === null || classFilter(p.classBounds)) &&
            (p.selectionError === null || typeof p.selectionError === 'string')) ||
        new Set(value.presets.map(p => p.id)).size !== value.presets.length ||
        !value.presets.some(p => p.id === value.defaultPreset) ||
        !value.modules.every(m => record(m) && typeof m.id === 'string' &&
            typeof m.active === 'boolean' && typeof m.hasGuide === 'boolean' &&
            Array.isArray(m.classes) && m.classes.every(term) &&
            Array.isArray(m.properties) && m.properties.every(term)) ||
        new Set(value.modules.map(m => m.id)).size !== value.modules.length) {
        throw new Error('Invalid visualization view catalogue');
    }
    return value as unknown as ViewMenu;
}

/** Start from the current YAML preset for fields that were not locally edited. */
export function readStored(value: unknown, menu: ViewMenu): StoredViews {
    const initial: StoredViews = {contractVersion: 1, active: menu.defaultPreset, overrides: {},
        custom: {base: menu.defaultPreset, changes: {}}};
    if (!record(value) || value.contractVersion !== 1 || typeof value.active !== 'string' ||
        !record(value.overrides) || !record(value.custom) || typeof value.custom.base !== 'string' ||
        !changes(value.custom.changes)) return initial;
    const ids = new Set(menu.presets.map(p => p.id));
    const overrides = Object.fromEntries(Object.entries(value.overrides)
        .filter(([id, edit]) => ids.has(id) && changes(edit))) as Record<string, Changes>;
    return {
        contractVersion: 1,
        active: value.active === CUSTOM || ids.has(value.active) ? value.active : menu.defaultPreset,
        overrides: structuredClone(overrides),
        custom: ids.has(value.custom.base) ? {base: value.custom.base, changes: structuredClone(value.custom.changes)} : initial.custom,
    };
}
function accepts(spec: Filter, iri: string): boolean {
    return !spec.exclude.includes(iri) && (spec.include === null || spec.include.includes(iri));
}
function toggled(spec: Filter, iri: string, checked: boolean): Filter {
    const exclude = new Set(spec.exclude);
    const include = spec.include === null ? null : new Set(spec.include);
    if (checked) { exclude.delete(iri); include?.add(iri); }
    else { exclude.add(iri); include?.delete(iri); }
    return {include: include === null ? null : [...include].sort(), exclude: [...exclude].sort()};
}

/** Independent tab state. The browser receives a presentation, never executable rules. */
export class VisualizationState {
    private state: StoredViews;
    constructor(readonly menu: ViewMenu, stored: unknown) {
        this.state = readStored(stored, menu);
    }
    saved(): StoredViews { return structuredClone(this.state); }
    private preset(): Preset {
        const id = this.state.active === CUSTOM ? this.state.custom.base : this.state.active;
        return this.menu.presets.find(p => p.id === id)!;
    }
    private edits(): Changes {
        if (this.state.active === CUSTOM) return this.state.custom.changes;
        return Object.hasOwn(this.state.overrides, this.state.active) ? this.state.overrides[this.state.active] : {};
    }
    private setEdits(edits: Changes): void {
        if (this.state.active === CUSTOM) this.state.custom.changes = edits;
        else this.state.overrides = {...this.state.overrides, [this.state.active]: edits};
    }
    configuration(): Configuration {
        const base = this.preset();
        return structuredClone({view: {...base.view, ...this.edits()}, render: base.render});
    }
    private exactClasses(): ClassFilter | null {
        return this.edits().classes ?? this.preset().classBounds;
    }
    presentation(): ViewPresentation {
        const config = this.configuration().view;
        const bounds = this.exactClasses();
        const modules = this.menu.modules.map(m => ({
            ...m, checked: config.visibleModules === null || config.visibleModules.includes(m.id),
            classes: m.classes.map(t => ({...t, editable: t.editable && bounds !== null,
                checked: bounds !== null && accepts(bounds, t.iri)})),
            properties: m.properties.map(t => ({...t, checked: accepts(config.properties, t.iri)})),
        }));
        return {
            active: this.state.active,
            tabs: [...this.menu.presets.map(p => ({id: p.id, name: p.name, description: p.description,
                changed: Object.hasOwn(this.state.overrides, p.id) && Object.keys(this.state.overrides[p.id]).length > 0})),
                {id: CUSTOM, name: 'Personalizzata', description: 'Configurazione locale modificabile',
                    changed: Object.keys(this.state.custom.changes).length > 0 || this.state.custom.base !== this.menu.defaultPreset}],
            modules, projectionMode: config.projectionMode, unrestrictedModules: config.visibleModules === null,
            selectionError: bounds === null ? this.preset().selectionError : null,
        };
    }

    /** Apply one explicit UI action; inherited class bounds become exact only on class edit. */
    apply(action: unknown): boolean {
        if (!record(action) || typeof action.kind !== 'string') return false;
        if (action.kind === 'select') {
            if (typeof action.id !== 'string' || action.id === this.state.active ||
                !this.presentation().tabs.some(t => t.id === action.id)) return false;
            this.state.active = action.id; return true;
        }
        // Reject controls originating from a tab that is no longer active.
        if (action.tab !== this.state.active) return false;
        if (action.kind === 'reset') {
            this.setEdits({}); return true;
        }
        if (action.kind === 'copy' && this.state.active !== CUSTOM) {
            this.state.custom = {base: this.state.active, changes: structuredClone(this.edits())};
            this.state.active = CUSTOM; return true;
        }
        const config = this.configuration().view;
        if (action.kind === 'module' && typeof action.id === 'string' && typeof action.checked === 'boolean') {
            const module = this.menu.modules.find(m => m.id === action.id);
            if (!module) return false;
            const selected = new Set(config.visibleModules ?? this.menu.modules.map(m => m.id));
            if (selected.has(module.id) === action.checked) return false;
            if (action.checked) selected.add(module.id); else selected.delete(module.id);
            this.setEdits({...this.edits(), visibleModules: [...selected].sort()});
            return true;
        }
        if (action.kind === 'term' && (action.field === 'classes' || action.field === 'properties') &&
            typeof action.iri === 'string' && typeof action.checked === 'boolean') {
            const field = action.field;
            const matching = this.menu.modules.filter(m =>
                (config.visibleModules === null || config.visibleModules.includes(m.id)) &&
                m[field].some(t => t.iri === action.iri && t.editable));
            if (matching.length !== 1) return false;
            const spec = field === 'classes' ? this.exactClasses() : config.properties;
            if (spec === null || accepts(spec, action.iri) === action.checked) return false;
            const edited = toggled(spec, action.iri, action.checked);
            this.setEdits({...this.edits(), [field]: field === 'classes'
                ? {...edited, includeSubclasses: false, excludeSubclasses: false} : edited});
            return true;
        }
        return false;
    }
}
