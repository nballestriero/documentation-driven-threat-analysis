# DDTA — Verifica Integration R2

Pacchetto completo sostitutivo di Integration R1. Correzione approvata: `requiresGoal` su Contract oppure ContractElement (anche composto), indipendentemente. `referenceTarget` ammetteva già i due ambiti. Nessuna nuova classe o relazione OWL. Nessuna propagazione implicita di goal ed effetti tra contratto e parti.

## Verifiche effettivamente eseguite

Ambiente Linux, Python 3.13.5, RDFLib 7.5.0. I risultati provengono dalle esecuzioni sulla copia candidata; non sono prove della GUI di VS Code o di un'installazione Windows.

| Suite | Superati | Saltati | Log |
|---|---:|---:|---|
| `review/verify.py` | 32/32 | 0 | VERIFY.log |
| `review/verify_r3.py` aggiornata | 61/61 | 0 | R3_VERIFY.log |
| `review/verify_r4.py` | 28/28 | 0 | R4_VERIFY.log |
| `integration/test_stage041.py` | 18/18 | 0 | INTEGRATION_R2_TESTS.log |
| `integration/run_regressions.py` | 78/83 | 5 | INTEGRATION_R2_VSCODE_REGRESSION.log |

I cinque skip richiedono pySHACL reale (assente nell'ambiente). Nessun fallimento o errore nelle esecuzioni finali. Le suite R2/R3/R4 sono verificatori di revisione, non il motore definitivo. La suite R3 finale e la suite R4 sono state rieseguite dopo le modifiche conclusive all'adattatore; le modifiche successive ai test LSP riguardavano soltanto l'adattatore di revisione e le guide, non il codice eseguito dal server.

## Esiti della correzione

- SEC-02: aggiunta di ddta:Contract alla union del dominio di requiresGoal.
- SEC-EXT-07: validazione puntuale dei due ambiti; rifiuto di target non ammessi e goal non dichiarati.
- EditingService originale: completamento della relazione e dei goal anche su Contract, con verifica negativa su SecurityEffect. Nuove dichiarazioni specialistiche e ricaricamento continuano a funzionare.
- Comparatore originale: binding dell'intero output al Contract concreto se tutte le occorrenze sono abbinate in modo completo e univoco. Nessuna proiezione implicita sull'unica radice. Il caso sintetico con due radici dimostra il binding locale, non una proprietà scientifica della firma digitale.
- Adattatore di revisione: osservazioni aggregate distinte da quelle degli elementi. Un requisito aggregato può risultare riconosciuto, con copertura non riconosciuta o indeterminato. I contributi non sono propagati automaticamente tra Contract ed elementi. La perdita di continuità aggregata non è interpretata come rimozione dimostrata.
- Esempio verificabile: `examples/contract-scope/CONTRACT_GOAL.ttl`, istruzioni e spiegazione in `CONTRACT_SCOPE.md`. I casi che modificano il target specialistico lo fanno soltanto nella copia in memoria, non nell'overlay originario.

## Integrità

Confronto SHA-256 con Integration R1: 481/481 file della baseline identici. Nessun file di R1 rimosso. Confronto semantico del TTL SECURITY generato: unico cambiamento strutturale, aggiunta di ddta:Contract alla union del dominio di requiresGoal; tutto il resto del grafo è isomorfo dopo l'esclusione della union confrontata. CORE, DATA, PROCESS, CRYPTOGRAPHY e motori preesistenti non vengono ulteriormente modificati. EditingService invariato. Vedere INTEGRATION_R2_INTEGRITY.txt.

## Limiti e promozione

Questa è la tappa 04.1 corretta e include il precedente reasoning sperimentale aggiornato. Non è ancora l'integrazione del Security Engine autonomo (04.2) e delle relative diagnostiche (04.3). I percorsi aggregati generali, la rimozione di effetti aggregati, le alternative e i cicli non sono qualificati. Nessun nuovo motore, schema SHACL qualificato, test della GUI, commit o push in questa revisione. `integration/prepare.py` crea un workspace separato, non modifica tesiStabile. Il commit e push restano subordinati ai test live e all'approvazione successiva al punto di arresto 04.5. Attori e Threat Modeling rimangono esclusi.
