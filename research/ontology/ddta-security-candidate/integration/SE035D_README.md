# SE-03.5d — Riepilogo strutturale dei cicli PROCESS

Baseline SE035C_R1, 158 test verificati su Windows. Nessuna modifica ontologica. Il servizio `ddta_process_paths.cycles` riassume le regioni fortemente connesse delle transizioni esplorate dal profilo supportato. Non enumera tutte le iterazioni e non presume un limite, terminazione, fattibilità o stato runtime. I prefissi mantengono il motivo storico `cycle-unsupported` (espansione non supportata), gli ID precedenti sono invariati. I risultati locali e di composizione contengono `cycles`. SECURITY trasporta il riepilogo, senza attribuzione di effetti agli Step. Si veda `tools/common/docs/DDTA_PROCESS_PATHS.md` nell'overlay per il contratto operativo.

```powershell
python .\integration\test_se035d.py
python .\integration\run_process_composition.py .\examples\paths\CONDITIONAL_CYCLE.ttl --process urn:ddta:path:Process
```

Il JSON eseguito contiene un candidato finito, un prefisso ciclico e una regione con due membri, ingresso ordinario, ritorno TRUE e uscita FALSE. Il risultato complessivo è incompleto perché le iterazioni non sono enumerate. Esempio topologico, non validazione SHACL completa.

Verifica: 6 nuove prove; 140 regressioni completate, totale 146. Integration R2 (18 prove) interrotta per timeout, non considerata superata. Log SE035D in verification. Regressione completa VS Code non eseguita. Limiti: regioni del solo profilo esplorato, non analisi esaustiva di topologie arbitrarie; WAIT, END_BRANCH, partecipanti complessi e ingressi indipendenti multipli restano per consolidamento. Nessuna nuova semantica temporale o ottimizzazione.
