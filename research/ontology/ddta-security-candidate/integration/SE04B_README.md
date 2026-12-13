# SE-04B — Pattern requirements

SEC-POL-01–06: recover the R4 selection mechanism (`review/policy_review.py`) using native Pattern Engine bindings and SE-04A `GoalEvaluator.evaluate_scope`. Requirements are additive and do not mutate the source graph. The selected scope retains the original match, bindings, policy ID and evidence IDs. Each pattern is evaluated once per analysis; policies may select different subsets. Transit evaluates only the explicitly bound sender/channel/receiver handoff; path evaluates a unique documented route. Ambiguous or missing scoped/upstream paths are unresolved, not noMatch. No goal-specific branches, ontology changes or schema changes. PROCESS candidate evaluation and LSP integration remain deferred.

## API

`analyze_goals(project, knowledge, snapshot, patterns=resolved_patterns, requirement_policies=rules, modules=active_modules)` uses the existing validated rules and evaluator. `--requirement-policy` (repeatable) selects explicit YAML sources in the candidate CLI; `--pattern-catalog` adds selected catalogs.

## Verification

13 SE-04B tests and 16 SE-04A regression tests passed locally. Full cumulative expected: 220 tests in 17 suites; not yet executed in full for this delta. Previous Windows checkpoint: 207/207.
