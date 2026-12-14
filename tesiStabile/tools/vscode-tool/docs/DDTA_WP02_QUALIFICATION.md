# DDTA — Collaudo di integrazione WP02

Data delle prove: 14 dicembre 2026. Baseline Git: `69206ed` (distribuzione stabile). Stato: prove automatiche e grafiche superate nel perimetro qui riportato; consolidamento documentale, non certificazione generale del framework o delle regole normative.

## 1. Ambiente e metodo

Windows PowerShell 5.1, Python 3.14, VS Code con estensione DDTA in modalità sviluppo, profilo isolato e Turtle Language Server autonomo `abhishekkundu25.turtle-language-server@0.24.0`. Progetto `security-integration-candidate` esterno al framework, modello plate-gate ridotto, sorgenti normative attive e misura demo SHACL. Cinque motori abilitati: contracts, patterns, vocabulary, security, shacl. Vocabulary configurato per CORE e SECURITY; gli altri moduli attivi non sono implicitamente sottoposti al controllo Vocabulary.

Le prove grafiche sono state svolte nella copia isolata; le correzioni sono state successivamente trasferite selettivamente in `tesiStabile`. Sei file esistenti verificati SHA256 rispetto ai payload; quattro test aggiunti alla discovery permanente, con adattamento del percorso radice di `test_parse_location.py`. Due file obsoleti della copia isolata (guida generale e test SECURITY con vecchi percorsi) sono stati esclusi dal trasferimento. Nessun modello di prova o trace temporaneo è stato trasferito.

## 2. Prove grafiche osservate

| Area | Stimolo e risultato osservato | Esito |
|---|---|---|
| VS-DOC-03, VS-EXT-04 | Prefisso non dichiarato, errore localizzato, spostamento della riga, ripristino non salvato; diagnostiche semantiche sospese durante l’errore e ripristinate dopo correzione | PASS |
| VS-EDIT-01/02 | Completamento contestuale di proprietà, FunctionType e ContentType | PASS nei casi provati |
| VOC-VAL-01/02/04 | Classe e predicato CORE sconosciuti: `VOC-UNKNOWN-TERM` localizzato. Oggetti ordinari esclusi dal perimetro come da specifica | PASS |
| SH-INT-04/05 | Nessuna falsa violazione per tipi specialistici attivi; misura negativa corretta senza salvataggio, warning SECURITY invariati; oggetto di categoria errata o sconosciuto con range vincolato segnalato | PASS |
| VS-RC-01/02 | SymmetricEncryption con input Plaintext e SymmetricKey, output Plaintext: `DDTA-RC-NO-SEMANTIC-OVERLAP`; sostituzione con Ciphertext rimuove la divergenza | PASS |
| SECURITY / Contracts | Output incompatibile: `SEC-ANALYSIS-UNRESOLVED`; output Ciphertext: effetto ideale risolto su EncryptionResult. Il payload plate-gate non collegato resta senza copertura dimostrata | PASS |
| Patterns / SECURITY | Report con match PAT-TRANSIT-01 e PAT-BOUNDARY-PAIR-01, valutazioni dei goal associate alle politiche ALL-TRANSIT e A-TO-B; PAT-COMM-01 senza match | PASS nei casi provati |
| VS-MOD-04 | Disattivazione e riattivazione di Vocabulary, Security e Contracts: rimozione e ripristino selettivi delle diagnostiche; gli altri risultati restano presenti | PASS |
| VS-RPT-01/02 | Analyze Entire Project: report con tutti i motori, revisioni e risultati strutturati; revisioni 21 e 22 confermano il confronto Contracts e la risoluzione SECURITY | PASS nei report verificati |

Il completamento specialistico basato sui Reference Contracts non è qualificato da queste prove; l’esecuzione interattiva SPARQL non è stata individuata nell’interfaccia corrente. Non si attribuisce un PASS generale a tutte le prove T01–T18 o a tutte le combinazioni di motori. La sicurezza ideale modellata non attesta la sicurezza dell’implementazione reale.

## 3. Registro delle anomalie

| ID | Causa e intervento | Stato |
|---|---|---|
| WP02-BUG-01 | SHACL non utilizzava correttamente le asserzioni normative di riferimento. `adapter.py` e `runtime.py` distinguono gli ingressi e mantengono il perimetro dei target iniziali | Corretto; prove grafiche e 16 regressioni superate |
| WP02-BUG-02 | Fallback di parsing privo della posizione puntuale. `source_index.py`, `workspace.py`, `lsp_server.py` conservano e pubblicano ParseIssue con fallback conservativo | Corretto; prove grafiche e 13 regressioni superate |
| WP02-BUG-03 | Più finding SECURITY producono proiezioni sovrapposte: trace temporaneo ha osservato 7 diagnostiche pubblicate, 4 posizioni visibili (tre sovrapposizioni). Non è un errore del conteggio dei goal semantici | Aperto, non bloccante; correzione rinviata alla fine dello sviluppo |

Il test esistente `test_external_syntax` in `test_lsp.py` è stato adeguato al nuovo contratto del documento estratto e verificato. Il trace di BUG-03 è stato rimosso; la correzione futura dovrà preservare finding, politiche ed evidenze, senza confondere la loro aggregazione grafica con la semantica.

## 4. Regressione automatica nella distribuzione stabile

Esecuzione `VERIFY.ps1 -RepoRoot $stable -Full` (pacchetto WP02 LSP test fix), senza pipeline PowerShell di redirezione. Il primo tentativo con `2>&1 | Tee-Object` si era interrotto per NativeCommandError sullo stream dei messaggi unittest; la ripetizione diretta è terminata con `PASS: standalone automated framework suites (not GUI qualification)` e `VERIFY OK`.

| Suite | Test riportati | Skip |
|---|---:|---:|
| Diagnostic | 9 | 0 |
| Ontology (Contracts incluso) | 115 | 0 |
| Vocabulary | 12 | 0 |
| SHACL | 65 | 0 |
| Patterns | 18 | 0 |
| VS Code | 96 | 1 |
| Visualization | 46 | 0 |
| Visualization PROCESS | 72 | 0 |
| Security integration (28 sottosuite) | 313 | 0 |
| Totale (36 esecuzioni) | 746 | 1 |

745 superati, zero fallimenti/errori, uno skip previsto (`test_missing_pyshacl_is_not_certification`, scenario di dipendenza assente). I messaggi dei test negativi non sono fallimenti. I 29 nuovi test sono inclusi nei totali: `test_shacl_reference_knowledge` 9, `test_shacl_scoped_runtime` 7, `test_parse_issue` 5, `test_parse_location` 8, tutti superati. Il log originale è stato fornito durante il collaudo; non è distribuito con queste guide.

## 5. Limiti e attività differite

- BUG-03: aggregazione diagnostica comune, senza perdita di evidenze.
- Report: leggibilità, indice, riepiloghi per motore e accesso alle evidenze; il recupero dei report su disco aveva restituito anche revisioni precedenti, causa non accertata. I report aggiornati sono stati verificati.
- Diagnostic Graph View: futura vista di sottografo con evidenze evidenziate, dopo l’evoluzione del Visualization Tool; nessuna implementazione WP02.
- Assistenza specifica per Reference Contracts e interfaccia SPARQL: da approfondire e pianificare, non qualificati.
- Eventuale controllo Vocabulary degli individui: estensione della specifica, non bug; VOC-VAL-01 esclude gli oggetti ordinari.

Riferimenti: [specifica VS Code](DDTA_VSCODE.md), [interni](DDTA_VSCODE_INTERNALS.md), [uso](DDTA_VSCODE_USAGE.md), [specifica SHACL](../../shacl-tool/docs/DDTA_SHACL.md), [interni SHACL](../../shacl-tool/docs/DDTA_SHACL_INTERNALS.md), [uso SHACL](../../shacl-tool/docs/DDTA_SHACL_USAGE.md). Il working plan operativo rimane esterno alla distribuzione stabile.
