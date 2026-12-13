# DDTA SECURITY — SE-02 / SE-03 candidate

This cumulative candidate includes the previously unpackaged SE-02 catalog,
schemas and loader, and the SE-03 descriptive interpreter. It preserves the
Integration R2 frozen baseline and applies an overlay only to a disposable
workspace. It is not a stable-repository installation package.

## Implementation

- `semantics.py`, `schemas/`, `query_context.py`: validated local catalog,
  immutable query snapshot, separate project/knowledge RDF roles.
- `interpreter.py`: execute SELECT and registered resolver, substitute output
  variables, produce validated payload and separate unresolved observations.
  Effect resolution precedes removal. Canonical output records yield stable
  SHA-256 IDs; duplicate output records merge rule IDs.
- `resolvers.py`: Adapter of the existing Contracts comparison and occurrence
  projection; dependencies provided explicitly to the interpreter (Registry,
  Dependency Injection). No cryptography-specific branch or Python rule import.
- `occurrences.py`: existing linear occurrence projection extracted from
  `review/verify.py`; no new copy model. The review source remains unchanged.
- `run_se03.py`: standalone candidate fixture runner, not the LSP adapter.

## Limits and open items

The new interpreter implements the actual SE-02 schema (query, optional
registered resolve, produce), not the earlier illustrative filter/evaluate
operators. SPARQL filtering stays in the query. The policy is selected and
recorded but not applied to goals; empty goalEvaluations and policySelections
are not positive evaluations. The CLI loads the prepared example's fixed
knowledge files, not arbitrary workspace configuration. The eventual engine
adapter must use KnowledgeContext and the common EngineResult/Findings protocol.

Reference comparison is reused without changes. Multiple concrete output
contracts are unresolved by that service; ambiguous candidates within one
contract are retained. The whole-contract mapping requires full bijective
coverage. Removal supports only one connected, unchanged root-element path
and a declared inverse plus explicit derived output. Aggregate/nested removal,
branching execution, arbitrary transformations and generalized path completeness
are not established. No claim is made about real implementation security.
Unresolved occurrences are returned separately, not yet localized/classified
Findings. Existing path search is intended for bounded review fixtures; it
has not been stress-tested on large cyclic graphs. The final adapter,
additional quality review, goal policy execution and live editor tests remain.

## Reproduction (PowerShell, from package root)

```powershell
python .\integration\test_se02.py
python .\integration\test_se03.py
python .\integration\test_stage041.py
$trial = Join-Path $env:TEMP ("ddta-security-se03-" + [guid]::NewGuid().ToString("N"))
python .\integration\prepare.py $trial
python .\integration\run_se03.py $trial .\examples\plate-gate\04_BOTH.ttl
```

Python and the original framework dependencies are required. No stable
repository files, Git index or remote are modified.

## Tests

See `verification/SE03_TESTS.log`, `SE03_SE02_REGRESSION.log` and
`SE03_INTEGRATION_REGRESSION.log`. The complete VS Code regression previously
stopped by timeout during SE-02; it has not been rerun in SE-03. No Windows
live test or stable deployment is claimed.
