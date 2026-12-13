# DDTA — Verifica di integrazione SECURITY

Riferimenti: SW-REPO-01, INT-API-05, DDTA_SOFTWARE_DEVELOPMENT.md §4.

## Esecuzione

Dalla radice del framework, installare le dipendenze documentate e avviare
`python -B verify_framework.py`. Il verificatore esegue le suite native e ogni
file `integration/test_*.py` in un processo indipendente. Per un singolo test
si può usare dalla stessa radice, ad esempio:

```powershell
python -B tools/security-tool/tests/integration/test_se03.py -v
```

Il set comprende i 28 file di test della verifica SECURITY e dei servizi
condivisi. Le asserzioni e le identità dei test sono preservate. L'esecuzione
completa richiede anche pyshacl e owlrl; non sostituisce la prova grafica VS Code.

## Sorgenti e isolamento

- `prepare.py` risolve la radice della distribuzione corrente dalla propria
  posizione. Copia il framework e prepara un progetto in una nuova directory
  esterna, utilizzando Ontology Tool e le sorgenti correnti.
- `candidate_test_support.py` espone i percorsi d'importazione di una copia
  isolata per processo, eliminata all'uscita.
- `prepare_final_trial.py` seleziona il profilo dei cinque motori e le shape
  dimostrative; usa modelli separati per la prova positiva e negativa.
- Gli esempi di progetto risiedono in `examples/security`, le definizioni
  normative nei rispettivi moduli sotto `ontologies`. Le fixture PROCESS e
  SHACL restano nei componenti proprietari.
- Solo le copie temporanee delle due schede ontologiche candidate sono rese
  utilizzabili dal generatore per la verifica sperimentale; gli originali
  conservano fence e stato. Le shape demo non qualificano il catalogo CORE.

Non sono richiesti il candidato storico, ZIP incrementali o una baseline
congelata. I test che alterano regole, registro o progetto lo fanno nelle
copie temporanee; non vengono scritti risultati nei sorgenti correnti.
