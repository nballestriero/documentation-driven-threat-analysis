# DDTA — SECURITY Integration R2 (pacchetto completo)

Unico pacchetto corrente di revisione; nessuna installazione in tesiStabile. La baseline inclusa è immutata, R1 storico in `reference/`. R2 rimane riproducibile con `review/verify.py`. R3 non introduce nuovi predicati, nuove classi o un ulteriore pilot astratto: integra lo standard e il primo caso Security by Design circoscritto.

## Tappa 01 — semplificazione concordata
`ontologies/security/DDTA_SECURITY.md`: due classi, sei relazioni; goal richiesti facoltativi su entità, Contract e ContractElement, effetti dedotti, protezione contestuale. Nessun costrutto di copia SECURITY. La specifica funzionale descrive l'informazione attesa, non dati runtime.

## Tappa intermedia — percorso informativo (R2)
`ontologies/data/DDTA_DATA.md` §§2.2, 6.4, 7.4, 8 e addendum R2: DATA-04/05, un contenuto per Step logico; DATA-06, contratti ed elementi condivisi, trasformazioni documentate. `examples/configuration/CONFIGURATION_PATH.md` e `examples/plate-gate/PLATE_READ_ANALYZE.md` riportano i percorsi verificati. Nessun nuovo predicato DATA.

## Tappa 02 — standard specialistico e prima analisi SECURITY (R3)

Leggere in ordine:

1. `ontologies/security/DDTA_SECURITY_SPECIALIST_STANDARD.md`: regole SEC-EXT-01–08 e responsabilità.
2. `ontologies/cryptography/CRYPTOGRAPHY_SECURITY.ttl`: applicazione/rimozione e target; nessuna modifica al vocabolario CRYPTOGRAPHY preesistente.
3. `examples/CONTEXT_TYPES.ttl`: protezione contestuale mediante ResourceType.
4. `examples/plate-gate/PLATE_SECURITY.md`: quattro versioni dello stesso caso, con percorsi e risultati reali. Aprire poi `01_PLAIN.ttl`, `02_ENCRYPTED.ttl`, `03_TUNNEL.ttl`, `04_BOTH.ttl`, separatamente.
5. `verification/REPORT_R3.md` e `verification/R3_RESULTS.json`: risultati e controprove.
6. `mapping/DDTA_SECURITY_MAPPING.md` e `mapping/ALIGNMENTS.ttl`: consultazione della conoscenza esterna, candidata e circoscritta.

Comandi dalla radice del pacchetto:

```powershell
python .\review\verify.py
python .\review\verify_r3.py
python .\review\verify_r3.py --case 02_ENCRYPTED
python .\review\verify_r3.py --validate-extension .\examples\extension\OTHER_KNOWLEDGE.ttl
```

Dipendenze: Python, rdflib e PyYAML come nella baseline. Le schede candidate sono generate in una directory temporanea, non promosse a normative nel repository. `review/specialist.py` e `review/security_review.py` sono adattatori circoscritti di revisione, non nuovi motori stabili.

## Tappa 03 — politiche associate a pattern (R4)

1. `ontologies/security/DDTA_SECURITY_POLICIES.md`: regole SEC-POL-01–06 e formato candidato.
2. `examples/policies/DDTA_POLICY_PATTERNS.md` e `definitions/`: due pattern acquisiti dal motore esistente, senza modificarlo.
3. `examples/policies/POLICIES.yaml`: tutti i transiti oppure gli scambi tra i confini della camera e del riconoscitore.
4. `examples/policies/LONG_PATH.yaml`: tratto più lungo, con PAT-COMM-01 originale.
5. `examples/policies/BOUNDARIES.ttl` e `NEW_COMMUNICATION.ttl`: aggiunte illustrative alla targa. Il verificatore rimuove i goal puntuali dalla copia in memoria per isolare l'effetto delle politiche.
6. `verification/REPORT_R4.md` e `R4_RESULTS.json`: risultati.

```powershell
python .\review\verify_r4.py
python .\review\verify_r4.py --case 04_BOTH --add-communication
```

## Tappa 04 — integrazione SECURITY e punto di arresto concordato

Il prossimo sviluppo si limita al completamento di SECURITY. Non aggiungere classi OWL per i percorsi o avviare il Threat Modeling. Rispettare `baseline/tesiStabile/tools/DDTA_VALIDATION_ARCHITECTURE.md` (in particolare PM-02, PM-04, PM-05 e §6), la guida software e le interfacce comuni. I criteri seguenti sono da verificare, non risultati già ottenuti.

| Passo | Criteri di accettazione |
|---|---|
| 04.1 Conoscenza | Acquisire SECURITY, overlay specialistici e politiche mediante configurazione esplicita e KnowledgeContext; convalidare la conoscenza e preservarne la provenienza. |
| 04.2 Security Engine | Motore autonomo con API/CLI, integrato attraverso EngineManager e contratto EngineResult; riuso dei servizi esistenti, nessuna duplicazione del comparatore o del riconoscitore di pattern; test positivi, negativi e regressioni R2–R4. |
| 04.3 Diagnostiche | Classificazione esterna tramite Diagnostic Tool e localizzazione tramite Semantic Source Locator; abilitazione selettiva, aggiornamento coerente con le revisioni del progetto e rimozione delle diagnostiche obsolete. |
| 04.4 VS Code | Verificare su buffer aperto aggiunta/modifica/eliminazione di una comunicazione selezionata dalla policy, comparsa e scomparsa della diagnosi e indipendenza dai controlli già funzionanti. |
| 04.5 Completamento automatico SECURITY | Suggerire classi, proprietà, goal dichiarati e tipi specialistici compatibili con il vocabolario attivo; verificare una nuova dichiarazione conforme senza aggiungere elenchi codificati o rami specifici SECURITY nell'EditingService. |

Al termine di 04.5, arrestare lo sviluppo di nuove funzionalità e fare un punto della situazione: documenti normativi e candidati, motori e interfacce, test realmente eseguiti (incluso VS Code), regressioni, limiti del reasoning, attività residue e decisione esplicita di promozione nella baseline. Nessuna installazione automatica in tesiStabile durante la revisione.

## Dopo il punto della situazione — attori e capacità (da progettare)

Prima del Threat Modeling, introdurre la conoscenza minima relativa agli attori e alle loro capacità, indipendentemente da STRIDE o altre metodologie. Distinguere il ruolo dell'attore dalla capacità operativa, dal contesto in cui può esercitarla e dall'autorizzazione. Considerare inizialmente lettura/accesso a contenuti, osservazione di comunicazioni e scrittura/modifica; il dettaglio e la formalizzazione saranno discussi e approvati successivamente. Non assumere che una capacità tecnica implichi autorizzazione, né che l'assenza di una dichiarazione dimostri l'impossibilità di agire. Non classificare automaticamente un attore come attaccante.

Obiettivo: rendere disponibile una descrizione riutilizzabile da future analisi di minaccia, senza anticipare categorie STRIDE, modelli di attacco, alberi o calcoli del rischio. Questa tappa è successiva al consolidamento SECURITY e precedente al Threat Modeling; nessuna nuova classe o relazione è approvata con questa nota.

## Limiti della revisione

Il percorso informativo e la copertura sono verificati nei casi lineari di R2–R4; non è una dimostrazione di analisi generale di ogni processo o della validità di un'implementazione. R4.1 aggiorna solo la documentazione: non esegue il piano di integrazione, non modifica il codice e non qualifica ulteriormente le shape SHACL.


## Avanzamento integrazione R2 (04.1, sostituisce R1)

Leggere `examples/contract-scope/CONTRACT_SCOPE.md`: correzione di SEC-02 e SEC-EXT-07. Sia Contract sia ContractElement sono target ammessi di requiresGoal; referenceTarget li ammetteva già. Nessuna propagazione automatica dei goal o degli effetti tra i due livelli. I test del Language Server verificano entrambi i target senza modificare EditingService.

Vedere `integration/README.md` e `verification/REPORT_INTEGRATION_R2.md`. Il pacchetto prepara una copia candidata, non installa la baseline. Il validatore e l'adattatore di revisione sono aggiornati. 04.2–05 (motore definitivo, diagnostiche e prova live) ancora da completare. I risultati storici R1 sono conservati come tali.

## Avanzamento SE-03.2b

Vedere `integration/SE032B_README.md`: rimozione su Contract con profilo lineare completo; 98 test eseguiti. Le note precedenti sono storiche.

## Avanzamento SE-03.5c

Vedere `integration/SE035C_README.md`: composizione strutturale dei richiami senza semantica temporale e senza attribuzione di effetti funzionali agli Step. 13 nuovi test superati; regressione parziale, 78 test totali completati. Prossimo: cicli di flusso e consolidamento del profilo PROCESS; poi valutazione funzionale dei SecurityGoal e caso di studio integrato.

## Avanzamento SE-03.5d

Vedere `integration/SE035D_README.md`: riepilogo strutturale dei cicli senza espansione infinita. 146 test completati, Integration R2 da ripetere. Prossimo: consolidamento PROCESS e verifica dei costrutti; poi SecurityGoal funzionali, diagnostiche e caso di studio integrato.

## Consolidamento PROCESS

`DDTA_PROCESS_PATHS_CONSOLIDATION_R1`: profilo strutturale, matrice di
tracciabilità e 8 nuove prove conservative. Nessuna modifica ontologica.
Si chiude lo sviluppo del profilo candidato; i costrutti fuori profilo
restano espliciti. Prossimo obiettivo: SE-04, valutazione funzionale dei
SecurityGoal, seguita dalle diagnostiche e dal caso integrativo.

## Verifica integrativa FUNCTIONAL_PATHS_R1

Il consolidamento PROCESS è verificato in Windows con 172 test. Si aggiunge
il servizio comune di associazione Function per call site, riutilizzando
PROCESS §9.3, e la proiezione funzionale ipotetica separata in SECURITY.
Vedere `integration/FUNCTIONAL_PATHS_README.md`, `examples/paths/*FUNCTION_USE.ttl`
e i relativi JSON. Nessuna nuova proprietà OWL, nessuna attribuzione di
proprietà agli Step, nessuna semantica temporale. Dopo verifica Windows e
promozione esplicita, commit/push della revisione concordata e ritorno a SE-04.
