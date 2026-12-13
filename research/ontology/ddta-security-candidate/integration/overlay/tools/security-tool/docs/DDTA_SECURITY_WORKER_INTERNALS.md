# DDTA — Implementazione del SECURITY Worker

## 1. Componenti e dipendenze

`ddta_security.adapter.SecurityAdapter` implementa l'hook `analyze` di `DDTAEngine[AnalysisContext]`. Il Template Method `DDTAEngine.run` costruisce e valida l'envelope comune. L'adattatore non avvia altri worker e non importa l'editor a runtime; il riferimento `AnalysisContext` è solo per la tipizzazione. Il manifest `tools/vscode-tool/server/engines.json` dichiara il modulo e le radici di importazione security-tool, ontology-tool e pattern-tool. Il coordinatore generale aggiunge common, diagnostic-tool e vocabulary-tool e avvia il sottoprocesso locale già esistente. Non cambia la versione del protocollo né lo schema della richiesta.

## 2. Flusso

1. `KnowledgeService` acquisisce le dichiarazioni normative e registra gli artefatti distinti. `worker_protocol` serializza contesto, grafi, identità RDF, metadati e revisioni. L'encoder/decoder comune conserva il contenuto catturato e verifica la revisione.
2. Il coordinatore verifica l'abilitazione, la copertura del modello, la validità della conoscenza e la freschezza del catalogo. L'artefatto obbligatorio per SECURITY è `security`; la dipendenza dal catalogo `patterns` è condizionale ai requisiti SEC-POL acquisiti.
3. L'adattatore valida le opzioni e usa `restore_semantics` per ripristinare `SemanticsSnapshot`. La funzione rimuove il campo digest dalla copia dei metadati del catalogo e ricalcola SHA-256 della rappresentazione JSON canonica già utilizzata da `load_semantics`. L'adattatore esclude il `manifestPath` aggiunto dall'acquisizione, estraneo al digest del catalogo. Il controllo è di integrità, non autenticazione e non una seconda acquisizione di fonti normative non fidate.
4. Per i soli pattern referenziati dalle politiche acquisite, `pattern_knowledge.restore` ricostruisce le definizioni risolte dal grafo immutabile e dai metadati già trasportati. Non esegue il loader dei file Markdown, né dipende dal risultato del worker Patterns.
5. Se `processIri` è omesso, `analyze_goals` riceve il grafo assertivo del modello e il grafo di confronto (OWL attivi e riferimenti), il catalogo, i pattern risolti e le politiche. Altrimenti `_process_iri` controlla la forma del selettore e l'adattatore invoca `analyze_paths` con `evaluate_goals=True` e gli stessi ingressi. Il servizio comune dei percorsi verifica il tipo del processo nel grafo materializzato; l'osservazione `process-not-typed` diventa errore di selezione. Il controllo sintattico non è un validatore completo RFC 3987 e non effettua accessi di rete. Il risultato nativo dei percorsi include già l'analisi globale: non eseguire una seconda analisi globale. Rimangono invariati gli algoritmi di riconoscimento, proiezione e valutazione, la materializzazione esistente e la facciata Contracts.
6. `SecurityDiagnosticAdapter.analyze` adatta il risultato con `include_analysis_issues=True`. La classificazione è acquisita mediante il servizio `ddta_diagnostics` dai documenti installati, non dai file normativi del progetto. L'hook restituisce output e finding; soltanto il Template Method esterno aggiunge l'envelope. Non si apre una seconda pipeline di coordinamento.
7. `EngineManager` verifica il risultato e rende disponibili i finding e il payload al report e al coordinatore editor. Il worker non sceglie posizioni di testo, non scrive report e non gestisce i buffer.

### Collegamento al ciclo editoriale comune

```mermaid
sequenceDiagram
    participant E as Editor
    participant L as Language Server
    participant M as Engine Manager
    participant S as Security Worker
    E->>L: didOpen / didChange
    L->>L: Indicizza buffer e acquisisce revisione
    L->>M: Analisi snapshot e motori abilitati
    M->>S: Contesto catturato e opzioni
    S-->>M: Risultati ed evidenze
    M-->>L: Risultato standard DDTA
    alt Generazione corrente
        L->>L: Localizzazione semantica
        L-->>E: publishDiagnostics
    else Generazione superata
        L->>L: Scarta pubblicazione obsoleta
    end
```

*Diagramma di sequenza generato da ChatGPT.*

Il controllo generico della sessione (`ddta/listEngines`,
`ddta/setEngineEnabled`) è descritto nella guida interna VS Code. Non è
un'interfaccia del Security Worker. SE-07C1 verifica attivazione, pubblicazione
e rimozione selettiva tramite il coordinatore e il worker reale;
SE-07 FINAL verifica inoltre il ciclo automatico SECURITY via stdio con il
worker reale: `didOpen`, correzione non salvata, nuova violazione, posizione
UTF-16, attivazione generica e conservazione dei file. Il report della revisione
corretta conferma che il worker è `completed` e i goal sono `covered`.
La prova grafica resta distinta e viene eseguita nel progetto temporaneo
preparato da `integration/prepare_final_trial.py`.

## 3. Proprietà, limiti e verifiche

Il contesto di conoscenza è immutabile per trasporto, le copie dei grafi e dei JSON appartengono ai consumatori. La modifica di una sorgente di progetto dopo la cattura non altera l'esecuzione dello snapshot precedente; il ricaricamento è responsabilità del servizio di acquisizione. Il worker valuta i percorsi PROCESS solo per selezione esplicita di un processo, senza enumerazione automatica dell'intero modello. Non calcola copertura runtime, non introduce un nuovo schema e non interpreta dati non dichiarati. L'adattatore diagnostico esistente raccoglie i finding da ciascuno scope senza fondere evidenze, conserva le assunzioni e tratta le limitazioni dei percorsi incompleti come osservazioni. Nessun nuovo algoritmo diagnostico o di attraversamento. La selezione di un solo processo non costituisce un limite al numero di candidati generati; il timeout comune resta applicabile. Le opzioni sono convalidate senza fallback implicito per identificatori sconosciuti. Lo stato `catalogDirty` blocca conservativamente la richiesta SECURITY anche se la vista dei soli moduli attivi fosse ancora disponibile; il reload è un'azione del coordinatore.

La verifica include integrazione con sottoprocessi reali, equivalenza con l'API nativa, politiche indipendenti, uso dei buffer indicizzati, cattura delle fonti, isolamento di una componente invalida, conoscenza senza catalogo Patterns, opzioni e condizioni incomplete. Non equivale a una prova del client grafico VS Code. Consultare la matrice di tracciabilità e i test `test_se07a.py` e `test_se07b.py` nella distribuzione di verifica.

[Specifica](DDTA_SECURITY_WORKER.md) · [Utilizzo](DDTA_SECURITY_WORKER_USAGE.md)
