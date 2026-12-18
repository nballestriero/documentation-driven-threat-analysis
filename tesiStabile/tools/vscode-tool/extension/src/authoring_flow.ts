/** Contract-driven authoring interaction, independent of VS Code widgets. */
export interface Choice {
    key: string;
    label: string;
    description?: string;
    detail?: string;
}

interface Field {
    name: string;
    type: string;
    required: boolean;
    allowedValues: string[] | null;
}

interface Sections {
    requiredSections: string[];
    optionalSections: string[];
    additionalSections: boolean;
    turtleAllowed: boolean;
    turtleRequired: boolean;
}

interface Category extends Sections {
    category: string;
    directory: string;
    identifierPattern: string;
    fields: Field[];
}

interface AuthoringContext {
    token: string;
    scope: 'complete' | 'partial';
    categories: Category[];
    projectDocument: Sections & {filename: string; observed: boolean};
}

interface Proposal {
    identifier: string;
    variant: string | null;
    projectPath: string;
    incomingReferences: {projectPath: string; kind: string}[];
}

interface Reference {
    identifier: string;
    category: string;
    projectPath: string;
    title: string | null;
}

interface AuthoringChoices {
    identifierStatus: string;
    proposals: Proposal[];
    referenceCandidates: Record<string, Reference[]>;
}

export interface Draft {
    projectPath: string;
    markdown: string;
    scope: 'complete' | 'partial';
}

export interface CreatedDocument {
    projectPath: string;
    uri: string;
    indexed: boolean;
    warning?: string;
}

/** Ports for request transport and user interaction; cancellation is undefined. */
export interface AuthoringPort {
    request<T>(method: string, params: object): Promise<T>;
    pick(choices: Choice[], prompt: string): Promise<string | undefined>;
    pickMany(choices: Choice[], prompt: string): Promise<string[] | undefined>;
    input(prompt: string): Promise<string | undefined>;
    confirm(draft: Draft): Promise<boolean>;
}

const choice = (key: string, label: string, description?: string, detail?: string): Choice =>
    ({key, label, description, detail});

const omit = choice('omit', 'Omit this optional field');
const manual = choice('manual', 'Enter manually');

/** Capture author-selected additional heading names without parsing Markdown. */
async function additionalSections(port: AuthoringPort): Promise<string[] | undefined> {
    const sections: string[] = [];
    while (true) {
        const name = await port.input('Additional section name (empty to finish)');
        if (name === undefined) return undefined;
        if (!name) return sections;
        sections.push(name);
    }
}

/** Ask only for options admitted by the effective section and Turtle contract. */
async function sectionChoices(port: AuthoringPort, sections: Sections): Promise<{
    optionalSections: string[];
    additionalSections: string[];
    includeTurtle: boolean;
} | undefined> {
    const optional = sections.optionalSections.length ?
        await port.pickMany(sections.optionalSections.map(s => choice(s, s)),
            'Select optional sections (required sections are always included)') : [];
    if (optional === undefined) return undefined;
    const additional = sections.additionalSections ? await additionalSections(port) : [];
    if (additional === undefined) return undefined;
    let includeTurtle = sections.turtleRequired;
    if (sections.turtleAllowed && !sections.turtleRequired) {
        const selected = await port.pick([choice('yes', 'Include Turtle block'),
            choice('no', 'Without Turtle block')], 'Optional Turtle declaration');
        if (selected === undefined) return undefined;
        includeTurtle = selected === 'yes';
    }
    return {optionalSections: optional, additionalSections: additional, includeTurtle};
}

type FieldValue = string | string[];
type FieldChoice = {value?: FieldValue} | undefined;

function referenceOptions(references: Reference[]): Choice[] {
    return references.map(r => choice('ref:' + r.identifier, r.identifier,
        r.title ?? r.category, r.projectPath));
}

/** Project the schema's supported field types; the server validates values. */
async function fieldChoice(port: AuthoringPort, field: Field,
    references: Reference[]): Promise<FieldChoice> {
    const name = field.name;
    if (field.type === 'documentReference') {
        const selected = await port.pick([
            ...referenceOptions(references), manual, ...(field.required ? [] : [omit]),
        ], name + ' — observed candidates or explicit reference');
        if (selected === undefined) return undefined;
        if (selected === 'omit') return {};
        if (selected === 'manual') {
            const value = await port.input(name + ' — enter document identifier');
            return value === undefined ? undefined : {value};
        }
        return {value: selected.slice(4)};
    }
    if (field.type === 'documentReferenceList') {
        const selected = await port.pick([
            choice('observed', 'Select observed references'), manual,
            ...(field.required ? [] : [omit]),
        ], name);
        if (selected === undefined) return undefined;
        if (selected === 'omit') return {};
        if (selected === 'manual') {
            const values: string[] = [];
            while (true) {
                const entered = await port.input(name + ' — identifier (empty to finish)');
                if (entered === undefined) return undefined;
                if (!entered) return {value: values};
                values.push(entered);
            }
        }
        const values = await port.pickMany(referenceOptions(references), name);
        return values === undefined ? undefined : {value: values.map(v => v.slice(4))};
    }
    if (field.type !== 'string') throw new Error('Unsupported authoring field type: ' + field.type);
    if (field.allowedValues !== null) {
        const selected = await port.pick([
            ...field.allowedValues.map(v => choice('value:' + v, v)),
            ...(field.required ? [] : [omit]),
        ], name);
        if (selected === undefined) return undefined;
        return selected === 'omit' ? {} : {value: selected.slice(6)};
    }
    const value = await port.input(name + (field.required ? '' : ' (empty to omit)'));
    if (value === undefined) return undefined;
    return !value && !field.required ? {} : {value};
}

/** Collect explicit choices; never generate Markdown or assign identities here. */
async function ordinaryRequest(port: AuthoringPort, context: AuthoringContext,
    category: Category): Promise<object | undefined> {
    const base = {token: context.token, category: category.category};
    const initial = await port.request<AuthoringChoices>('ddta/documentationAuthoringChoices', base);
    const selected = await port.pick([
        ...initial.proposals.map(p => choice('id:' + p.identifier, p.identifier,
            p.projectPath, p.incomingReferences.length ?
                'Existing references: ' + p.incomingReferences.map(r =>
                    r.projectPath + ' (' + r.kind + ')').join(', ') : undefined)),
        manual,
    ], 'Identifier — ' + initial.identifierStatus);
    if (selected === undefined) return undefined;
    const identifier = selected === 'manual' ?
        await port.input('Identifier — ' + category.identifierPattern) : selected.slice(3);
    if (identifier === undefined) return undefined;
    const choices = await port.request<AuthoringChoices>('ddta/documentationAuthoringChoices',
        {...base, identifier});
    const metadata: Record<string, FieldValue> = Object.create(null);
    metadata.id = identifier;
    for (const field of category.fields) {
        if (field.name === 'id') continue;
        const result = await fieldChoice(port, field, choices.referenceCandidates[field.name] ?? []);
        if (result === undefined) return undefined;
        if (result.value !== undefined) metadata[field.name] = result.value;
    }
    const sections = await sectionChoices(port, category);
    if (sections === undefined) return undefined;
    return {...base, kind: 'ordinary', metadata, ...sections};
}

/** Orchestrate one complete interaction; no write request before confirmation. */
export async function createDocument(port: AuthoringPort): Promise<CreatedDocument | undefined> {
    const context = await port.request<AuthoringContext>('ddta/documentationAuthoringContext', {});
    const selected = await port.pick([
        ...context.categories.map(c => choice('category:' + c.category, c.category, c.directory)),
        ...(context.projectDocument.observed ? [] :
            [choice('project', context.projectDocument.filename, 'Project document')]),
    ], 'Select document category');
    if (selected === undefined) return undefined;
    let request: object | undefined;
    if (selected === 'project') {
        const title = await port.input('Project document title');
        if (title === undefined) return undefined;
        const options = await sectionChoices(port, context.projectDocument);
        if (options === undefined) return undefined;
        request = {token: context.token, kind: 'project', title,
            sections: [...options.optionalSections, ...options.additionalSections]};
    } else {
        const category = context.categories.find(c => 'category:' + c.category === selected);
        if (!category) throw new Error('Unknown document category.');
        request = await ordinaryRequest(port, context, category);
    }
    if (request === undefined) return undefined;
    const draft = await port.request<Draft>('ddta/documentationDraft', request);
    if (!await port.confirm(draft)) return undefined;
    return port.request<CreatedDocument>('ddta/documentationCreate', {
        request, preview: {projectPath: draft.projectPath, markdown: draft.markdown},
        confirmPartial: draft.scope === 'partial',
    });
}
