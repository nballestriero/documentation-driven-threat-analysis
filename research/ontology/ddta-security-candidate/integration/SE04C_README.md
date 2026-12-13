# SE-04C — Candidate-scoped goal evaluation

Reuse the common Process Path Analyzer, the SE-03 evidence interpreter and the SE-04A/B evaluator without changing their ontologies or schemas. `analyze_paths(..., evaluate_goals=True)` evaluates the model, local step/access projection and conditional functional hypothesis separately. Default descriptive API remains unchanged. Model pattern matches are projected, not recomputed: missing scope roles produce unresolved results or omitted matches. Omitted explicit requirements are reported in `goalEvaluationScope`; they are not failures. No global evidence is imported into local payloads. Runtime completion and feasibility remain unknown; no effects are attributed to individual steps. No merged functional/access security state or nested call flattening.

## CLI

Use `run_se03.py WORKSPACE MODEL --process urn:ddta:function-use:P --evaluate-goals`. Existing `--policy`, `--requirement-policy`, `--pattern-catalog` and `--knowledge` options remain available. The conditional function example does not itself declare the goal used by the tests: `test_se04c.py` adds `requiresGoal` to the graph in memory.

## Verification

13 new tests passed locally after correcting the test pattern YAML. Cumulative expected: 233 tests in 18 suites. Previous Windows checkpoint: 220/220.
