# DDTA — Reference contract comparison R2

Status: review candidate; no normative extension to CORE. R2 addresses the five findings RC-R1-F01–F05 from the experimental corpus (15 cases and seven variants).

## Responsibility and boundaries

Read-only comparison of a project RDF graph and separate knowledge RDF graph (generated CORE and selected specialist modules). No specialist vocabulary is built into the algorithm. It neither validates the language (SHACL/ontology validation remain separate) nor establishes security properties. It does not assert adoption, RDF identity, or new types. References remain optional. All returned matches are comparison evidence, not RDF statements.

## API and command line

```python
from ddta_ontology.reference_comparison import compare
from rdflib import URIRef
result = compare(project_graph, knowledge_graph, URIRef('urn:project:Function'), mode='explore')
```

The caller supplies graphs in memory; no files are required by the API. `mode='explore'` is the default for interactive assistance; `mode='explicit'` records a requested comparison. Both return reference-relative differences when semantic overlap exists. `reference=URIRef(...)` selects a particular available reference instead of default most-specific selection (the selection is not an adoption assertion).

```powershell
python compare_reference_contracts.py --project project.ttl --knowledge core.ttl cryptography.ttl --function urn:project:Function --mode explicit
```

Run from `tools/ontology-tool`; use the existing generator to produce ontology Turtle from normative YAML. The command writes JSON to stdout; it does not change sources. Multiple project files may be supplied. Full IRIs are used. A diagnostic is not a process failure; malformed input/CLI usage is a separate failure.

## Algorithm

1. Follow `specializesFunctionType` in knowledge; select the most specific available reference per direction, retaining incomparable owners separately. This does not inherit security guarantees.
2. An absent concrete contract yields a reference-available hint. A wholly untyped concrete contract is not compared (`not-adopted` means no semantic adoption evidence, not a declaration of intent). Declared types with no compatible overlap yield `no-evidence` and `NO-SEMANTIC-OVERLAP` information, not a finding of incompatibility. Both modes retain these eligibility rules.
3. Enumerate paths using `hasContractElement` and `hasSubContractElement`, retaining direct parent relations. Concrete types cover the reference types when the latter are a subset of the concrete type closure under `specializesContentType`. Names and ordering are not evidence. Untyped nodes may serve as structural candidates, never confirmed semantic matches.
4. Enumerate partial injective mappings respecting parent paths and shared RDF identities within a selected reference owner, jointly across directions when both are eligible. Score first by number of typed correspondences, then structural candidates. Report only matches common to every maximum-scoring mapping; retain ambiguous alternatives. Scoring is a reviewable implementation policy, not an OWL entailment.
5. In both modes compare known cardinality bounds, report additional elements that occur in no optimal mapping (excluding explicitly identified identity-conflict candidates), and report missing required elements when the parent occurrence is matched. An absent bound is unknown (CORE does not define a literal for infinity). Extra input/output is a documentary difference, not a security finding. Residual untyped candidates produce hints only when there is supporting semantic evidence. A matched untyped container does not imply type equivalence.
6. A shared reference identity with distinct uniquely supported concrete identities at eligible positions produces `SHARED-IDENTITY-NOT-PRESERVED` with the related occurrences (one diagnostic per affected occurrence). This describes the available documentary evidence, not different runtime values. Ambiguous local candidates do not justify this specific finding. Compatible content documented at a different structural position produces `STRUCTURE-DIFFERENCE` with reference and candidate concrete paths, instead of an ordinary missing-element finding; additional-element findings keep links to the structural paths. These findings do not establish that the alternative position is semantically equivalent.
7. For each additional-element diagnostic, compare coverage at the same concrete path across other selected references in the same direction. Keep each comparison distinct: `covered-elsewhere` means a confirmed match elsewhere; `possibly-covered-elsewhere` means a candidate in another optimal mapping (or an identified identity-conflict candidate); `undetermined` means some other comparison lacks a completed matching result; `not-matched-in-selected-references` is scoped to the selected references and does not establish a globally unexpected element or vulnerability. The evidence includes other reference owners and IRIs. No reference fusion is performed.
8. Guard cycles and bound search; exceeding the limit returns unresolved rather than selecting a partial search result.

## Diagnostics and editor compatibility

Result contains `function`, `mode`, `comparisons`, `diagnostics`. Each comparison has direction, reference owner, reference/concrete IRIs, status and matching paths. Diagnostic codes have `DDTA-RC-` prefix; severity is `hint`, `information` or `warning`. Differences are warnings in both modes (R2 policy proposed for review), never normative errors. `conditionalOnReference: true` and `adoptionAsserted: false` express the documentary scope. Diagnostics associated with a selected comparison include `direction`, `functionType`, `reference`, `concrete`; generic selection failures may not have such a context. Evidence is JSON-compatible. `location` is null until a source adapter associates RDF subjects and properties with actual text ranges. Messages can be translated by a future editor adapter. No source modification is performed.

R2 keeps the original API and CLI, adds context/evidence fields, and replaces the provisional `STRUCTURE-OR-IDENTITY` classification with more specific evidence when supported. Consumers must not interpret absence of warnings as proof of conformity or security. A future adapter may group related diagnostics, choose display severity and add LSP ranges, related locations and code actions.

## Roadmap and known limits

R2 is not a complete RC-01–RC-09 acceptance. Matching uses bounded exhaustive search; larger contracts need performance testing, cancellation, caching and incremental analysis. No source maps, language server, editor extension or workspace configuration exist yet. Use named RDF individuals for reproducible identifiers. Shared identity checking across differently selected reference owners, general classification of competing mappings, explicit comparison with zero semantic overlap and handling declared incompatibility need further review. Missing maximum is not infinity. No domain-specific risk rules or security conclusions are implemented.

DDTA architectural decisions to incorporate into the working plan: keep framework and projects separate; one framework installation supports independent projects and project-specific extensions. Tools remain reusable APIs and CLI adapters, with structured diagnostics, in-memory input and future linting support. Finish CORE, revise PROCESS and DATA, complete CRYPTOGRAPHY, then consolidate tools and implement VS Code integration. Provide installation/configuration, tool operation and project authoring guides. Current repository layout is intentionally unchanged.
