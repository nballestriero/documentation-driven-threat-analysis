# SE-03.5a — Linearizzazione logica dei gruppi a completamento totale

Baseline SE034_R1; nessuna modifica alle ontologie o al repository stabile. Riferimenti: PROCESS §7.2, CORE schede Function e ProcessStep. Il servizio comune enumera le permutazioni dei partecipanti isolati ALL, N_OF_M con N=M e ANY con un solo membro; non valuta SUCCESS/TERMINATED ma conserva il criterio. `Completion` è un record immutabile, non una nuova entità RDF. L'adattatore SECURITY conserva la prosecuzione documentata del controllo e non crea archi tra partecipanti. L'API precedente resta utilizzabile; il contenitore JSON sperimentale aggiunge `completions` (vuoto per i percorsi senza gruppi). I risultati storici SE034 sono mantenuti come tali.

Profilo limitato a partecipanti ordinari distinti, senza successioni proprie, invocazioni o controlli annidati. I vincoli sulle Function non sono attribuiti agli Step. Le soglie parziali, invocazioni, cicli e WAIT/END_BRANCH restano esplicitamente incompleti. Nessuna simulazione temporale né ottimizzazione. La proiezione locale non valuta ancora gli effetti funzionali dipendenti dall'ordine.

## Riproduzione

```powershell
$trial = Join-Path $env:TEMP ("ddta-se035a-" + [guid]::NewGuid().ToString("N"))
python .\integration\prepare.py $trial
python .\integration\run_se03.py $trial .\examples\paths\UNORDERED_ALL.ttl --process urn:ddta:se034:Process --knowledge .\examples\paths\ISOLATED_ALTERNATIVES_KNOWLEDGE.ttl
```

Il JSON effettivo è in `examples/paths/UNORDERED_ALL_RESULT.json`. Due candidati, quattro evidenze contestuali e due archi di accesso per ciascuno, nessun arco fra partecipanti. L'esempio originale OCR produce quattro candidati completi e due prefissi incompleti per invocazione. La topologia complessiva rimane incompleta.

## Verifica

12 nuovi test, 123 test di regressione, tutti superati (135 totali). Il test plate fixture di SE033 è aggiornato al nuovo confine di analisi. Log in `verification/SE035A_test_*.log`. La regressione completa VS Code non è stata eseguita.
