# DDTA — SECURITY candidate / FUNCTIONAL_PATHS_R1

**Status:** source snapshot for continued development; not an installation of
SECURITY into `tesiStabile`. The common Process Path Analyzer is promoted
separately. No ontology status is changed, and the active VS Code integration
is unchanged. SE-04 (SecurityGoal evaluation), SE-05 diagnostics, SE-06–08,
and the integrated case study remain open.

## Layout

- `ontologies/`: candidate normative sheets, specialist overlays and declarative
  evaluation rules (including the candidate DATA adjustments).
- `integration/overlay/`: candidate implementation, general documentation and
  candidate LSP/extension changes, excluding the common service now maintained
  under `tesiStabile/tools/common/`.
- `examples/`, `integration/test_*.py`: original fixtures and 15 test suites.
- `mapping/`, `previous-mappings/`, `review/`: prior research and review sources.
- `verification/`: reports, result files and summaries; historical raw logs are
  retained in the original distribution rather than added to Git.

The historical guides and review scripts retain their original relative paths
for reproduction. The baseline, `integration/overlay/tools/common`, and
optional external/reference snapshots are deliberately absent from this tree.
Do not run the original integration commands directly from this directory.

## Reproduction (Windows PowerShell)

```powershell
$repo = "$env:USERPROFILE\Documents\TESI"
$candidate = Join-Path $repo 'research\ontology\ddta-security-candidate'
$trial = Join-Path $env:TEMP ('ddta-functional-paths-' + [guid]::NewGuid().ToString('N'))
python -B "$candidate\reproduce.py" --repo-root $repo --destination $trial --run-tests
```

The helper reconstructs `baseline/tesiStabile` from Git commit `c1f77ea` and
checks all 481 expected files by SHA-256. It restores the seven common overlay
files from the live repository only if their bytes match the verified
snapshot (a line-ending conversion is permitted only to recover the exact
hash). If the common files are modified later, supply `--common-ref` with the
commit that introduced this version. Tests run in the temporary layout, not
in the repository. The original source ZIP and hash are recorded in
`reproduction_manifest.json`. For historical external reviews only, supply
`--source-zip` with the exact original `DDTA_FUNCTIONAL_PATHS_R1.zip`; this
restores `external/` and `reference/` to the temporary copy. Neither the old
ZIP nor the external ontology snapshots are committed here.

Expected checkpoint: 191 integration tests in 15 suites. See
`verification/FUNCTIONAL_PATHS_SUMMARY.txt` and `verification/WINDOWS_VALIDATION.md`.
The earlier review scripts may need the optional external sources. The full
VS Code regression/live editor verification is not claimed by this checkpoint.

## Reading order

1. `integration/FUNCTIONAL_PATHS_README.md` and the three `*FUNCTION_USE.ttl`
   examples/results in `examples/paths/`.
2. `integration/overlay/DDTA_DOCUMENTATION_GUIDE.md` (candidate guide).
3. `ontologies/security/DDTA_SECURITY.md` and the specialist standard.
4. `ontologies/security/DDTA_SECURITY_ANALYSIS.md` and policies.
5. `tesiStabile/tools/common/docs/DDTA_PROCESS_PATHS.md` and its consolidation
   matrix (in the repository, not this directory).

PROCESS resolves the functions associated with alternative invocations. It
never assigns an effect to an internal ProcessStep or implies invocation
completion. SECURITY hypotheses require conforming completion, explicit
functional precedence and documented representation correspondence; they are
not observations of runtime state. No automatic transfer through
`isDerivedFrom`, no goal evaluation yet, no new ontological terms in this
promotion.

Repository hygiene: LF is used in this candidate directory. The sole mixed-EOL
historical Turtle file was normalized; trailing whitespace/extra final blank
lines were removed from six other historical files. RDF graph isomorphism
and the Python AST were checked for the affected executable sources.

## R2 — Ricostruzione esatta della baseline

Tre blob del commit `c1f77ea` differiscono dal pacchetto sperimentale per una sola riga vuota finale. La riparazione avviene solo in memoria, per i tre percorsi e SHA-256 Git registrati nel manifest. Il risultato deve coincidere con lo SHA-256 originale della baseline; ogni altra differenza resta bloccante. Nessun file stabile viene modificato da questa riparazione.

## R3 - Git baseline reference

The production manifest pins `c1f77ea`, the verified TESI baseline.
The synthetic test commit must never be embedded in the distribution.
All baseline path and SHA-256 checks remain mandatory.

## SE-04A — Requisiti puntuali (candidato)

L'API opt-in `analyze_goals` popola `goalEvaluations` riutilizzando le evidenze
SE-03. Vedere `integration/SE04A_README.md`. La regressione attesa comprende
207 test in 16 suite; la nuova suite contiene 16 prove. Le valutazioni con
pattern e alternative PROCESS rimangono da integrare. La descrizione del
checkpoint precedente sopra resta storica.

### SE-04B

Pattern requirements reuse SE-04A evaluation. See `integration/SE04B_README.md`. Expected cumulative regression: 220 tests in 17 suites.

### SE-04C

Candidate-scoped goal evaluation uses the existing common PROCESS service and SE-04A/B evaluator. See `integration/SE04C_README.md`. Expected cumulative regression: 233 tests in 18 suites.

### SE-05A

Goal findings reuse the common diagnostic classifier and EngineResult protocol. See `integration/SE05A_README.md`. Expected cumulative regression: 244 tests in 19 suites. Source-range localization and additional issue diagnostics remain subsequent work.

### SE-05B

The existing source locator and generic LSP publisher accept SECURITY goal
findings without production code changes. See `integration/SE05B_README.md`.
Expected cumulative regression: 253 tests in 20 suites. Worker activation
remains SE-07; additional issue diagnostics remain SE-05C.

### SE-05C

Existing analysis observations can be exported through the common diagnostic
adapter with `include_analysis_issues=True`. See `integration/SE05C_README.md`.
Expected cumulative regression: 261 tests in 21 suites.
