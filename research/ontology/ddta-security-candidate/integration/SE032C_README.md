# SECURITY SE-03.2c — esecuzione della semantica di copertura

Pacchetto candidato cumulativo da COVERAGE_AUTHORING_R1, nessuna installazione.

## Comportamento e architettura

- Catalogo 1.1: SEC-R6-DESCENDANTS e SEC-R6-TARGET, query locali e resolver
  registrati. I modi sono selezionati nella conoscenza e nelle query, non
  tramite una distinzione Python tra algoritmi crittografici.
- Fase effect-coverage separata dopo la risoluzione e la rimozione. Il record
  derivedCoverage conserva originEvidence e concretePath; il record originario
  non viene duplicato. Nessuna propagazione su trasformazioni, fratelli o antenati.
- Il payload candidato 1.0 ammette il nuovo tipo di record; i consumatori futuri
  devono usare lo schema aggiornato. Controllo dei link e del prefisso del percorso.
- Riutilizzo reference_paths e unique_element_paths, Registry, Adapter,
  Dependency Injection e snapshot esistente. Composizione ambigua/ciclica
  non risolta. Un modo non gestito produce un'osservazione unsupported.
- Il modello e la conoscenza non vengono modificati. Nessuna nuova ontologia.

## Verifica

```powershell
python .\integration\test_coverage_execution.py
python .\integration\test_coverage_authoring.py
python .\integration\test_se032.py
python .\integration\test_se03.py
python .\integration\test_se02.py
python .\integration\test_stage041.py
```

90 prove passate nella copia di lavoro (10 nuove + 80 precedenti); i conteggi
attesi del catalogo nei test SE02 sono stati aggiornati da 5 a 7 regole/query.
Log SE032C_* in verification. Le vecchie guide/report documentano le revisioni
storiche. La regressione completa VS Code non è stata eseguita.

## Riproduzione dell'esempio della guida

```powershell
$trial = Join-Path $env:TEMP ("ddta-coverage-" + [guid]::NewGuid().ToString("N"))
python .\integration\prepare.py $trial
python .\integration\run_se03.py $trial .\examples\coverage\ENCRYPTED_COMPOSITE.ttl
```

Il risultato JSON è salvato in examples/coverage e nella guida candidata.
Il test di integrità è sintetico: non è un'implementazione della firma.
Rimozione sull'intero Contract (SE-03.2b), percorsi alternativi, valutazione dei
requisiti e Findings restano da realizzare. La copertura derivata descrive
l'occorrenza originaria; non è una garanzia di persistenza lungo altri percorsi.
