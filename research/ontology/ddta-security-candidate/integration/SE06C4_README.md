# SE-06C4 — Chiusura della revisione software

Checkpoint di partenza: `ecc922833d548cb6a6a2f52549618d6f93656403`.

## Evidenze

Log Windows `Testo incollato(20261213-143010).txt`: SHA-256 pacchetto SE06C3C conforme; 25 target già applicati, 72 guardie, baseline 481 e common 7 conformi. 292/292 test candidato in 24 suite; 402/404 test nativi in otto suite, tutti con exit code 0, due skip, runner `incomplete` exit 2. Totale 694 superati su 696. Python 3.14.3, RDFLib 7.6.0, PyYAML 6.0.3, markdown-it-py 4.3.0, pyparsing 3.3.3, jsonschema 4.26.0, pyshacl 0.31.0, owlrl 7.6.2. Non equivale a prova GUI o compilazione TypeScript.

Q-07: il test opzionale richiedeva DDTA_TEST_DOCS e una composizione storica CORE/PROCESS/SECURITY (31 classi, 26 datatype properties, 53 object properties, 12 individui). Non recuperata la fixture storica; sostituito il test, non il motore. La nuova verifica usa la distribuzione stabile effettiva: cinque Markdown normativi, quattro moduli CORE/CRYPTOGRAPHY/DATA/PROCESS, 24 classi (15 CORE, 4 PROCESS, 5 DATA), 14 datatype properties (2 CORE, 12 PROCESS), 50 object properties (30 CORE, 17 PROCESS, 3 DATA), 29 individui CRYPTOGRAPHY. Conteggi riscontrati anche per record, congelati nel test. Verifica selezione file, generazione deterministica e dichiarazioni OWL Ontology. Le dichiarazioni SECURITY candidate continuano a essere qualificate nelle suite di integrazione. Al consolidamento SE08 aggiornare esplicitamente le aspettative di distribuzione. Eseguito localmente l'intero file test_ontology_tool.py dopo la sostituzione: 20 test superati senza skip. Da ripetere su Windows dopo APPLY; nessun codice operativo cambiato.

Q-08: test_missing_pyshacl_is_not_certification superato localmente dopo SE06C3C in ambiente privo di pyshacl, log `targeted-location-and-missing.txt` (4 prove, tutte OK). Lo skip Windows è intenzionale e resta visibile. Non modificare la dipendenza dell'ambiente principale. Le evidenze sono di ambienti distinti, non un singolo run 696/696.

## Decisioni e limiti residui

Q-01 loader comune verificato (15 test dedicati); Q-04 originEvidence obbligatorio (7 test dedicati). Q-02/Q-06 Visualization rinviati a dopo integrazione VS Code e prova generale, inclusa migrazione YAML. Q-03 ricollocazione materializzazione RDF e Q-05 codec non modificati: nessuna necessità operativa accertata. Helper selected in cycles.py congelato, correzione documentale al consolidamento. PEP 8/257/484 non certificati integralmente; annotazioni generiche, lunghezze e docstring residue restano documentate. Revisione integrale documentazione tesi differita. Nessun nuovo algoritmo, ontologia, worker o modifica diretta a tesiStabile. SE07 deve integrare il worker SECURITY e verificare isolamento, pubblicazione diagnostiche, revisione e configurazione esplicita. Il checkpoint deve includere esclusivamente i delta SE06, non i precedenti SE04/05 già committati.
