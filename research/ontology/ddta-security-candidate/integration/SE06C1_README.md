# SE-06C.1 — Regressione funzionale generale

Checkpoint ecc9228 con SE-06A/B/B.3 applicati. La regressione Windows B.3 attesta 270 test in 22 suite. Nessuna modifica operativa ai motori.

## Inventario

La fonte delle suite e delle dipendenze è `tesiStabile/verify_framework.py` della baseline ricostruita. Sono presenti 54 file test_*.py nelle directory native, non 54 suite indipendenti. Le otto invocazioni di discovery sono diagnostic-tool/tests, ontology-tool/tests (include Contracts e il corpus di 102 casi), vocabulary-tool/tests, shacl-tool/tests, pattern-tool/tests, vscode-tool/tests, visualization-tool/tests, visualization-tool/tests/process. Le 22 suite del candidato restano distinte; non sommare automaticamente casi sovrapposti. Common è esercitato tramite i suoi consumatori e i test PROCESS già eseguiti. La compilazione TypeScript (script npm compile), le verifiche manuali GUI e l'attivazione del worker SECURITY non sono incluse nel runner Python.

## Esecuzione

Ricostruire il candidato tramite reproduce.py senza --run-tests; eseguire `python -B <trial>/integration/run_framework_regression.py <nuova-directory-esterna>`. Il runner usa prepare.py e le costanti e environment() del verificatore nativo, conserva un log per suite e summary.json in regression-logs. Exit 0: tutte le suite eseguite, nessuna anomalia contabilizzata; 1: almeno un subprocess fallito; 2: verifica incompleta (dipendenze mancanti, skip, expected failures, conteggi assenti). --allow-missing è solo per investigazione, non qualifica una verifica completa. Nessuna installazione automatica delle dipendenze.

## Evidenza locale

Preparazione del candidato riuscita e controllo prerequisiti eseguito su Python 3.13.5. Mancano pyshacl e owlrl; il runner ha prodotto status incomplete, senza eseguire le suite native. La verifica generale Windows rimane da eseguire. Il rapporto JSON registra le versioni effettive. Non dichiarare conformità qualitativa in base ai soli test. SE-06C.2/3/4 devono esaminare pattern, dipendenze, PEP 8/257/484, Google-style, commenti motivazionali e tracciabilità alle specifiche. Riferimenti: DDTA_SOFTWARE_DEVELOPMENT.md e DDTA_VALIDATION_ARCHITECTURE.md; osservazioni SQ-SEC-01–07 nel rapporto SE-06B.3.
