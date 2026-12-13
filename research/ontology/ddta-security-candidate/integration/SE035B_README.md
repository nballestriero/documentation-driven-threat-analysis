# SE-03.5b — Completamento parziale e prosecuzione

Baseline SE035A_R1. Nessuna modifica OWL o alla baseline stabile. PROCESS §7.2: ANY e N_OF_M sono condizioni minime di eleggibilità, non XOR né meccanismi temporali. Il servizio comune enumera sottoinsiemi ordinati di dimensione da N a M, mantenendo gruppo, soglia, criterio, membri idonei ipotizzati e residui indeterminati. `steps` è l'ordine candidato, `eligible` è ordinato per identificativo per stabilità. Il profilo rimane limitato ai gruppi isolati di partecipanti ordinari. Per i residui non è assunta cancellazione, fallimento o esecuzione tardiva.

L'adattatore SECURITY conserva la prosecuzione dichiarata e non inventa archi. La proiezione parziale non ridefinisce il gruppo; la dichiarazione integrale è nei metadati. I payload locali non dimostrano assenza di effetti dei membri residui. Le analisi dei goal e degli effetti dipendenti dall'ordine rimangono future. Gli ID a completamento totale restano stabili; il JSON sperimentale aggiunge minimum, eligible e undetermined, più metadati di ambito per le ipotesi parziali. I JSON storici delle revisioni precedenti non sono rigenerati.

## Riproduzione

```powershell
$trial = Join-Path $env:TEMP ("ddta-se035b-" + [guid]::NewGuid().ToString("N"))
python .\integration\prepare.py $trial
python .\integration\run_se03.py $trial .\examples\paths\UNORDERED_ANY.ttl --process urn:ddta:se034:Process --knowledge .\examples\paths\ISOLATED_ALTERNATIVES_KNOWLEDGE.ttl
```

Il JSON effettivo è `examples/paths/UNORDERED_ANY_RESULT.json`: quattro ipotesi, due con residuo indeterminato (due evidenze ciascuna), due con tutti idonei (quattro evidenze ciascuna). Nessuna valutazione dei goal. Il primo tentativo locale di riproduzione è stato respinto perché la directory di destinazione esisteva già; esecuzione ripetuta con una nuova sottocartella e completata.

## Verifica

10 nuovi test e 135 test di regressione passati. Due test SE035A aggiornati al nuovo comportamento ANY/N_OF_M. Log `verification/SE035B_test_*.log`. Regressione completa VS Code non eseguita.
