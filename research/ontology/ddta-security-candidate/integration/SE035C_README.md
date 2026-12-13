# SE-03.5c — Invocazioni strutturali PROCESS

Baseline candidata SE035B_R1 (145 test verificati anche su Windows). Nessuna modifica alle ontologie o alla baseline stabile. Il servizio comune espone `enumerate_composition`, senza dipendenze da SECURITY; il chiamante mantiene la propria topologia locale e registra le invocazioni. Nessun appiattimento, attesa, completamento implicito, sincronizzazione o attribuzione di effetti funzionali. Riferimenti: PROCESS §§9.1–9.2, PRC-COMP-03.

```powershell
python .\integration\test_se035c.py
python .\integration\run_process_composition.py .\examples\paths\INVOKED_PROCESS.ttl --process urn:ddta:invocation:Caller
python .\integration\run_process_composition.py .\baseline\tesiStabile\tools\visualization-tool\tests\fixtures\process\examples\PLATE_GATE_PROCESS_TEST.ttl --process 'https://example.org/ddta/plate-gate#RecognizePlateNumberProcess'
```

Il primo esempio ha due percorsi locali del chiamante, uno del callee, un call link e complete=true. Il secondo ha sei candidati locali, due call link al retraining, composizione incompleta per ingresso non documentato. Le chiamate ricorsive potenziali sono segnalate senza espansione; non costituiscono necessariamente violazioni ontologiche. Il servizio non valuta le condizioni, non sostituisce SHACL e non tratta ancora invocazioni su controlli o partecipanti complessi. SECURITY espone soltanto metadata del richiamo e mantiene sconosciuti gli effetti del chiamato. La verifica della relazione tra analisi funzionale e operativa è rimandata al caso di studio integrativo concordato.

Nuove prove: 13/13. Sono stati aggiornati i due test SE033 sulle invocazioni per il nuovo profilo. Regressioni completate: SE035B (10), SE035A (12), SE034 (9), SE033 (16), SE032B (8), Coverage Execution (10). Totale verificato 78. La sessione di regressione si è interrotta per timeout prima del completamento delle altre suite: Coverage Authoring, SE032, SE03, SE02, Integration R2 (80 prove residue). Non sono dichiarate superate per questa revisione. I log completati hanno prefisso SE035C. La regressione completa VS Code resta distinta.
