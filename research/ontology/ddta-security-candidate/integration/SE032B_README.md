# SE-03.2b — Whole-contract removal (candidate)

Extends Coverage Execution R1. SEC-R5 now recognizes a conservative complete
whole-contract inverse profile. No vocabulary changes. `isDerivedFrom` remains
restricted to ContractElement: contract identity is explicit, never inferred
from equal member sets. Every member must follow the same unique linear
occurrence path, with the same contract explicitly attached at each port.
The output contract must have an unambiguous bijection of direct element
derivations preserving nesting. The declared inverse and removesEffect must
also match. Partial, changed-shape, cyclic or unresolved cases do not establish
whole-contract removal. This is not a general equivalence or transformation
algorithm. Branches, parallelism and cycles remain to be addressed separately.

SEC-R5 v1.1 / catalog 1.2 produces `originEvidence` for both element and contract
removals. The existing resolver signature is extended with an optional output;
old rules and payloads without the field remain readable. New results validate
that the linked direct evidence has the same effect, goal, source and origin.
Historical direct and derived coverage remain intact. No new coverage is
inferred for the output and no independent effect is erased. The example in
the authoring guide was regenerated with the current catalog.

The existing path and contract services are reused (Adapter, Registry,
Dependency Injection, Immutable Snapshot). No cryptography-specific branches.
The new structural profile is an operational resolver, not a new domain fact.

## Verification

```powershell
python .\integration\test_se032b.py
python .\integration\test_coverage_execution.py
python .\integration\test_coverage_authoring.py
python .\integration\test_se032.py
python .\integration\test_se03.py
python .\integration\test_se02.py
python .\integration\test_stage041.py
```

98 tests passed (8 new + 90 regression), logs SE032B_* in verification.
Full VS Code regression not rerun. No stable installation. Goal evaluation,
common findings and live engine activation remain pending.
