# SECURITY — SEC-07, authoring della copertura (R1 candidata)

Base: DDTA_SECURITY_ENGINE_SE032_R1, verificata anche su Windows dall'utente.
La revisione aggiunge una classe, una relazione e due individui al vocabolario
candidato SECURITY; nessuna modifica a CORE, PROCESS, DATA o Contracts.

## Decisioni candidate

- `SecurityEffect -> hasCoverageSemantics -> CoverageSemantics`, 0..1.
- `TargetOnly`: solo target; `IncludedDescendants`: parti effettivamente
  incluse, ricorsivamente. Assenza: nessuna deduzione di copertura derivata.
- Il tipo funzionale applica l'effetto già dichiarato. Il progettista non
  asserisce la semantica nel modello. Protezioni contestuali invariate.
- La validità ontologica di un nuovo modo non dimostra che esista una regola
  operativa corrispondente. Non attribuire coperture per modi non supportati.

## File aggiornati

- `ontologies/security/DDTA_SECURITY.md`: scheda SEC-07 candidata.
- `ontologies/security/DDTA_SECURITY_SPECIALIST_STANDARD.md`: SEC-EXT-09.
- `ontologies/cryptography/CRYPTOGRAPHY_SECURITY.ttl`: dichiarazione sull'effetto esistente.
- `ontologies/cryptography/DDTA_CRYPTOGRAPHY_SECURITY.md`: spiegazione.
- `integration/overlay/DDTA_DOCUMENTATION_GUIDE.md`: guida generale aggiornata
  nella copia candidata (la baseline storica rimane immutata).
- `integration/overlay/tools/security-tool/ddta_security/specialist.py`: validazione.
- `integration/test_coverage_authoring.py`: 8 prove.
- `verification/COVERAGE_*.log`: log delle cinque suite; 80 test superati.
- `verification/COVERAGE_SECURITY_GENERATED.ttl`: output effettivo del generatore,
  con promozione tecnica delle schede solo nella copia temporanea.

## Riproduzione

Dalla radice del pacchetto:

```powershell
python .\integration\test_coverage_authoring.py
python .\integration\test_se032.py
python .\integration\test_se03.py
python .\integration\test_se02.py
python .\integration\test_stage041.py
```

La regressione completa VS Code non è stata eseguita; i verificatori storici
`review/` e i vecchi report documentano le versioni precedenti, non sono
qualificati per il nuovo vocabolario. Non installare nella baseline stabile.

## Limiti e seguito

Questa consegna valida l'authoring e l'acquisizione; l'interprete SE03 rimane
invariato e NON produce ancora coperture derivate, né tratta i modi nuovi
come semantica eseguibile. Il futuro JSON della guida e il test di rimozione lungo
l'intero Contract saranno completati nel passaggio operativo. Il contratto
stabile Signing è ancora assente: l'esempio di firma è didattico. Non usare
questa revisione per conclusioni sulla copertura complessiva dei goal.
