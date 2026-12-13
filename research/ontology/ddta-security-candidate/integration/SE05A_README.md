# SE-05A — Security diagnostic adapter

## Scope and dependencies

Checkpoint `3e542fc`: SE-04 remains frozen. This adapter implements the
DG-EVD-01–07, DG-CLS-01–03 and common EngineResult v1 contracts, without
changing the evaluator, ontology, common path service, or other engines.

`ddta_security.diagnostics.collect_findings(project, result)` accepts an
asserted project RDF graph and an existing `Analysis` or `analyze_paths`
envelope from that same project. It produces unclassified findings for the
four non-covered aggregate goal states. A covered result, no-match selection,
omitted requirement, unprojected match or absent hypothesis is not itself a
finding. Existing rule/topology/access issues are retained in the original
payload; converting them is outside this initial goal diagnostic adapter.

`diagnose(project, result, policy_source=...)` uses `SecurityDiagnosticAdapter`
(DDTAEngine Template Method), `load_catalog`, `load_policy`, `classify`,
`validate_evidence` and `validate_result`. The output is the common versioned
result with unchanged semantic content and classified finding records. The
ordinary Analysis payload is wrapped with its original issues; path envelopes
remain intact. There is no default Python severity mapping. The caller must
explicitly supply a valid diagnostic policy (path or dictionary).

## Classification (initial proposals)

| Code | Design | Review |
| --- | --- | --- |
| SEC-GOAL-PARTIAL | warning | error |
| SEC-GOAL-NOT-DEMONSTRATED | warning | error |
| SEC-GOAL-NOT-EVALUATED | information | warning |
| SEC-GOAL-CONTRADICTED | warning | error |

These policies are initial configurable choices, not new semantic rules.
Contradicted is translated only when supplied by the existing evaluator.
The adapter does not generate a contradiction or vulnerability inference.
Missing policy classifications use the common configuration-error behavior.

## Evidence and location

A point requirement has a primary triple anchor only if the exact assertion
exists in the project graph. Otherwise use a resource anchor. Pattern-derived
requirements have a resource anchor and retain original policy/match/binding
metadata; never invent a requiresGoal assertion. Project operation and step
resources are contextual anchors. All references are semantic, not coordinates.
The existing source locator and its integration with the language server are
next steps; this phase does not claim source-range resolution. Model and path
findings are kept separate, including path identity, condition/branch, and
functional assumptions; actual feasibility and runtime state remain unknown.

## Verification

`python -B integration/test_se05a.py` in a reconstructed candidate runs eleven
new tests. Cumulative regression target: 244 tests in 19 suites. The existing
`reproduce.py --run-tests` discovers the new suite automatically.
