/** VS-DOCS-16–19: exercise the client workflow without the editor runtime. */
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {createDocument} = require('../out/authoring_flow.js');

const category = {
    category: 'Synthetic', directory: 'synthetic', identifierPattern: 'S-[0-9]+',
    fields: [
        {name: 'id', type: 'string', required: true, allowedValues: null},
        {name: 'title', type: 'string', required: true, allowedValues: null},
        {name: 'mode', type: 'string', required: false, allowedValues: ['active']},
        {name: 'parent', type: 'documentReference', required: true},
        {name: 'links', type: 'documentReferenceList', required: false},
    ],
    requiredSections: ['Body'], optionalSections: ['Evidence'],
    additionalSections: true, turtleAllowed: true, turtleRequired: false,
};
const projectDocument = {
    filename: 'project.md', observed: false, requiredSections: ['Scope'],
    optionalSections: [], additionalSections: true, turtleAllowed: false,
    turtleRequired: false,
};
const reference = {identifier: 'P-1', title: 'Parent', category: 'P', projectPath: 'p.md'};
function fixture(answers, options = {}) {
    const calls = [];
    const scope = options.scope || 'complete';
    const draft = {projectPath: 'synthetic/S-1.md', markdown: '# Draft\n', scope};
    const created = {projectPath: draft.projectPath, uri: 'file:///new', indexed: true};
    const next = () => {
        assert.ok(answers.length, 'unexpected prompt');
        return answers.shift();
    };
    return {calls, draft, created, port: {
        async request(method, params) {
            calls.push([method, params]);
            if (method === 'ddta/documentationAuthoringContext') return {token: 't', scope,
                categories: [category], projectDocument};
            if (method === 'ddta/documentationAuthoringChoices') return {
                identifierStatus: scope, proposals: scope === 'partial' ? [] :
                    [{identifier: 'S-1', projectPath: draft.projectPath, incomingReferences: []}],
                referenceCandidates: {parent: [reference], links: [reference]},
            };
            if (method === 'ddta/documentationDraft') {
                if (options.fail) throw new Error('stale');
                return draft;
            }
            if (method === 'ddta/documentationCreate') return created;
            throw new Error(method);
        },
        async pick(items) {
            const answer = next();
            if (answer !== undefined) assert.ok(items.some(i => i.key === answer));
            return answer;
        },
        async pickMany(items) {
            const answer = next();
            if (answer !== undefined) assert.ok(answer.every(key => items.some(i => i.key === key)));
            return answer;
        },
        async input() { return next(); },
        async confirm(value) {
            assert.deepEqual(value, draft);
            return next();
        },
    }};
}
const ordinary = () => ['category:Synthetic', 'id:S-1', 'A title', 'value:active',
    'ref:P-1', 'observed', ['ref:P-1'], ['Evidence'], 'Extra', '', 'yes', true];
test('dynamic category, fields, references, sections and exact confirmed preview', async () => {
    const f = fixture(ordinary());
    assert.deepEqual(await createDocument(f.port), f.created);
    const req = f.calls[3][1];
    assert.deepEqual({...req.metadata}, {id:'S-1', title:'A title', mode:'active',
        parent:'P-1', links:['P-1']});
    assert.deepEqual(req.optionalSections, ['Evidence']);
    assert.deepEqual(req.additionalSections, ['Extra']);
    assert.equal(req.includeTurtle, true);
    assert.deepEqual(f.calls[4], ['ddta/documentationCreate', {request:req,
        preview:{projectPath:f.draft.projectPath, markdown:f.draft.markdown}, confirmPartial:false}]);
});
test('partial scope supports explicit identity, omitted fields and manual references', async () => {
    const f = fixture(['category:Synthetic','manual','S-2','Title','omit','manual','P-2',
        'manual','P-3','P-4','',[],'','no',true], {scope:'partial'});
    await createDocument(f.port);
    const req = f.calls[3][1];
    assert.deepEqual({...req.metadata}, {id:'S-2', title:'Title',parent:'P-2',links:['P-3','P-4']});
    assert.equal(f.calls[4][1].confirmPartial,true);
});
test('project document follows its own declared contract', async () => {
    const f = fixture(['project','Title','Extra','',true]);
    await createDocument(f.port);
    assert.deepEqual(f.calls[1][1], {token:'t',kind:'project',title:'Title',sections:['Extra']});
});
test('cancellation at first selection never creates', async () => {
    const f = fixture([undefined]);
    assert.equal(await createDocument(f.port),undefined);
    assert.equal(f.calls.length,1);
});
test('cancellation mid-flow never requests a draft or write', async () => {
    const f = fixture(['category:Synthetic','id:S-1',undefined]);
    assert.equal(await createDocument(f.port),undefined);
    assert.equal(f.calls.length,3);
});
test('declining preview never creates', async () => {
    const answers = ordinary(); answers[answers.length-1] = false;
    const f = fixture(answers);
    assert.equal(await createDocument(f.port),undefined);
    assert.equal(f.calls.length,4);
});
test('stale preview rejects before creating', async () => {
    const f = fixture(ordinary(), {fail:true});
    await assert.rejects(createDocument(f.port),/stale/);
    assert.equal(f.calls.length,4);
});
