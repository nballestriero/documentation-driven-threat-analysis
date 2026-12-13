# DDTA — SECURITY Worker

## 1. Responsabilità e contratto

Il worker SECURITY integra la valutazione documentale della sicurezza nell'infrastruttura DDTA. Non definisce classi ontologiche, nuovi algoritmi di riconoscimento o politiche di severità. L'analisi globale comprende il riconoscimento degli effetti, la valutazione dei requisiti espliciti e dei requisiti associati ai pattern selezionati nella conoscenza di progetto, e le osservazioni di analisi. I risultati non attestano un'esecuzione conforme, l'assenza di vulnerabilità o la sicurezza del sistema reale.

La specifica architetturale comune `DDTA_VALIDATION_ARCHITECTURE.md` (KC-07/08, INT-API-03/04/05, VS-MOD-01/03) e la specifica del Security Engine definiscono i rispettivi contratti; il worker ne stabilisce l'adattamento. Il profilo predefinito è l'analisi dell'intero modello. L'opzione `processIri` seleziona esplicitamente un processo e delega l'analisi dei suoi candidati all'API specialistica `analyze_paths`, mantenendo anche il risultato globale. Non si enumerano automaticamente tutti i processi.

## 2. Requisiti verificabili

| ID | Requisito | Verifica |
|---|---|---|
| SEC-W-01 | Registrazione `security` nel manifest comune, ingresso `ddta_security.adapter.analyze`, Template Method comune, attivazione esplicita | test_registration |
| SEC-W-02 | Eseguire il motore esistente sul modello completo e sulla conoscenza catturata, preservando il risultato nativo e le osservazioni | test_native_result |
| SEC-W-03 | Ripristinare il catalogo già validato e le definizioni dei pattern senza riaprire i file normativi di progetto. Rifiutare un digest incoerente | test_captured_sources, test_catalog_restore |
| SEC-W-04 | Distinguere politica di valutazione e classificazione; la seconda non modifica risultati ed evidenze | test_evaluation_policy, test_classification_independent |
| SEC-W-05 | Rifiutare opzioni sconosciute; non certificare contesti incompleti o catalogo non aggiornato; non eseguire un motore disabilitato | test_invalid_options, test_incomplete_and_disabled |
| SEC-W-06 | Isolare una conoscenza SECURITY invalida dagli altri motori; non richiedere un catalogo Patterns per i soli requisiti espliciti | test_peer_isolation, test_point_only |
| SEC-W-07 | Selezionare un processo mediante IRI esplicito, rifiutare selezioni invalide senza fallback e preservare il risultato nativo globale o per percorsi | test_native_equivalence, test_invalid_selector |
| SEC-W-08 | Conservare scope, identità dei percorsi, ipotesi, osservazioni e revisioni; non attribuire effetti a un percorso incompleto | test_branch_scopes, test_incomplete_prefix, test_classification, test_buffer_revision |

## 3. Ingressi e risultati

L'ingresso è il contesto comune catturato (`AnalysisContext`) e un dizionario di opzioni JSON. Il progetto deve selezionare SECURITY e un catalogo di valutazione valido. I requisiti SEC-POL sono quelli delle sorgenti esplicitamente selezionate: il worker non ne inventa altri. Il catalogo Patterns è richiesto solo per tali requisiti; la libreria Patterns serve comunque per i servizi RDF già riusati dall'interprete. Il coordinatore deve ricevere `fullModel=true` e conoscenza valida e aggiornata. Un profilo disabilitato non avvia il worker. Una configurazione SECURITY non acquisita o invalida rende la richiesta incompleta; se è stata acquisita solo la conoscenza per l'editing e manca il catalogo di valutazione, la richiesta esplicita fallisce con una motivazione.

Le sole opzioni ammesse sono `evaluationPolicy` (ID presente nel catalogo; omissione: default dichiarato), `diagnosticPolicy` (`design` o `review`; omissione: `design`) e `processIri` (IRI assoluto di un processo del modello, riconosciuto nel grafo materializzato). L'omissione di `processIri` seleziona l'analisi globale. Null, identificatori relativi, non testuali, non risolvibili come processo o contenenti caratteri non ammessi sono rifiutati. Non si espandono prefissi e non si interrogano risorse remote. Le politiche diagnostiche sono documenti YAML della distribuzione installata, distinti dalle politiche di valutazione nel contesto di progetto. Le severità non sono codificate nell'adattatore. In questa interfaccia non si forniscono percorsi arbitrari per le politiche diagnostiche. I documenti installati devono rimanere invariati durante la sessione; la scelta della politica è registrata nelle singole diagnostiche.

Il risultato usa l'envelope DDTA `protocolVersion: 1`, `findings` e `payload`. Senza `processIri`, il payload specialistico mantiene `payload` (schema SECURITY 1.0) e `issues` (osservazioni). Con `processIri`, il payload specialistico è l'envelope nativo di `analyze_paths` con `evaluate_goals=True`: `process`, `topologyComplete`, `topologyIssues`, `modelAnalysis`, `paths` e gli altri campi nativi. `modelAnalysis` resta separato da `paths[].analysis` e dalle ipotesi `paths[].functionalUse.hypothesis`; i finding conservano `evaluationScope` e gli identificatori di processo e percorso pertinenti. Una topologia incompleta non è un errore tecnico: conserva osservazioni e risultati parziali, senza payload locale o ipotesi per i prefissi incompleti. Nessuna valutazione di fattibilità delle condizioni o di stato runtime. Il coordinatore conserva stati di esecuzione e revisioni e proietta i finding comuni. L'adattatore include le osservazioni di analisi già supportate dalla diagnostica SECURITY; non inventa coordinate sorgente. La localizzazione e la pubblicazione LSP appartengono ai servizi comuni dell'editor. `completed` significa completamento tecnico, non assenza di errori o warning semantici.

[Utilizzo](DDTA_SECURITY_WORKER_USAGE.md) · [Implementazione](DDTA_SECURITY_WORKER_INTERNALS.md)
