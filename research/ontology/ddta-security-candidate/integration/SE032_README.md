# DDTA SECURITY — SE-03.2 candidate

Cumulative successor of DDTA_SECURITY_ENGINE_SE03_R1. The frozen baseline is
unchanged. This is a disposable candidate, not an installer for tesiStabile.

## Change and rationale

- `occurrences.py`: reuse the existing contract-path enumerator in `specialist.py`.
  A port identifies an element only if exactly one (contract, full element path)
  exists. Cyclic composition invalidates the port; repeated element identities
  are excluded from the projection. Root and nested roles can participate in
  explicit handoffs. Composition is not an information-flow edge.
- `resolvers.py`: SEC-R5 checks the originating contract and full concrete path
  against the evidence binding, rather than restricting it to one root.
  Input and output must be distinct and explicitly related by `isDerivedFrom`,
  with one compatible origin and one documented unchanged representation path.
  No parent/child effect inheritance or implicit copying is introduced.
- The original read/write profile still binds only a single root; this change
  does not infer a storage correspondence for its descendants.
- `test_se032.py`: eight acceptance tests, with synthetic non-cryptographic
  specialist knowledge. Existing SE-02, SE-03 and integration suites rerun.

No ontology declarations, YAML rules, query files, JSON schemas or Contracts
implementation are changed. This is an extension of a generic resolver, not a
new specialist rule. The occurrence graph remains a local analysis structure.

## Supported scope and limits

A composed ContractElement can have an effect in its own right; a nested
ContractElement can be resolved and its effect removed on a uniquely documented
linear path. A whole Contract remains a distinct local evidence target; its
multi-root transport and inverse-removal binding are not established. The
current schema documents derivations between ContractElements, not between
Contracts. No inference from partial transport or individual member removal to
whole-contract removal is made. Ambiguous paths remain unresolved. Arbitrary
branching, process path enumeration, parallelism and execution loops are not
implemented here. Composition cycles are rejected in the projection, not
execution cycles. No performance claim, goal evaluation, stable installation,
Windows live editor test, or full VS Code regression is made.

## Reproduction (PowerShell from extracted package root)

```powershell
python .\integration\test_se032.py
python .\integration\test_se03.py
python .\integration\test_se02.py
python .\integration\test_stage041.py
```

The new fixtures are built programmatically from the existing OTHER_PROJECT and
OTHER_KNOWLEDGE files. For the existing plate example use `prepare.py` and
`run_se03.py` as in SE03_README.md. See verification/SE032*.log for actual test
output. All 72 tests passed in the candidate environment; full VS Code regression
was not rerun. Dependency deprecation warnings are present in test logs.
