# DDTA — Guida allo sviluppo software

## 1. Principi

I motori sono indipendenti dall’editor e specializzati per capacità di elaborazione, non per dominio ontologico. Un motore può usare più ontologie; una ontologia può servire più motori. Nuova conoscenza conforme allo standard deve essere acquisibile senza modificare i motori. Nuove capacità di elaborazione possono richiedere un modulo software distinto. L’editor coordina i moduli abilitati; non duplica gli algoritmi. L’isolamento di eventuali processi e la configurazione editor sono responsabilità dell’infrastruttura di integrazione, non dei motori. Un modulo può essere utilizzato tramite la sua API senza gli altri motori non necessari.

Per i contratti software interni del framework in sviluppo adottare una sola versione operativa (INT-API-05 nella [specifica architetturale](DDTA_VALIDATION_ARCHITECTURE.md)). Non mantenere implementazioni o adattatori obsoleti per retrocompatibilità: aggiornare insieme schemi, produttori, consumatori, test e guide. La storia delle modifiche resta in Git; le versioni del protocollo servono a rifiutare incompatibilità. Non riscrivere codice funzionante senza una motivazione verificabile.

### SW-REPO-01 — Una sola distribuzione corrente

La directory `tesiStabile` contiene esclusivamente le guide, ontologie, implementazioni, esempi, configurazioni e test correnti. Non contiene ZIP incrementali, backup, log di sviluppo, piani operativi, script di ricostruzione delle baseline né versioni superate. Il materiale operativo temporaneo non è tracciato nel repository. La distribuzione è autonoma: installate le dipendenze documentate, le verifiche e l'esecuzione non dipendono da archivi precedenti o da percorsi esterni al framework, salvo gli input di progetto e le dipendenze esplicite. Le fixture di regressione sono aspettative di comportamento corrente, non implementazioni alternative. Una modalità sperimentale dichiarata e supportata non è una versione precedente del software.

## 2. Documentazione

La forma, la struttura comune e le convenzioni di pubblicazione delle guide
seguono lo [standard editoriale della documentazione DDTA](../DDTA_EDITORIAL_STANDARD.md).
Le tre responsabilità della documentazione software sono specificate di seguito.

Per ogni componente significativo mantenere una specifica `<COMPONENT>.md`, una guida `<COMPONENT>_USAGE.md` per l’interfaccia esterna e una guida `<COMPONENT>_INTERNALS.md` per lo studio del codice e la manutenzione. La specifica è l’autorità sui comportamenti, la guida esterna mostra installazione e input/output, la guida interna descrive responsabilità, tipi, algoritmi, flussi, scelte e limiti. Le guide usano testo al presente, senza riferimenti a fasi di sviluppo o a contesti accademici specifici. Le versioni appartengono ai metadati e ai registri delle modifiche. I diagrammi Mermaid di architettura software sono distinti dai diagrammi ontologici generati dal renderer; attribuire esplicitamente le figure generate da ChatGPT.

## 3. Convenzioni Python

Adottare [PEP 8](https://peps.python.org/pep-0008/), [PEP 257](https://peps.python.org/pep-0257/) e [PEP 484](https://peps.python.org/pep-0484/) con docstring in stile Google (`Args`, `Returns`, `Raises`, `Notes`, `References`, quando pertinenti). I tipi descrivono le interfacce e i dati, non sostituiscono la validazione runtime. Documentare le API pubbliche e le funzioni interne significative, gli effetti collaterali e le precondizioni. Commentare le scelte non ovvie, non le istruzioni banali. Usare nomi significativi e responsabilità limitate; evitare dipendenze circolari, copie di algoritmi e astrazioni prive di utilità. Preferire piccole funzioni testabili senza frammentare artificialmente algoritmi coesi. I riferimenti in docstring e commenti collegano le funzioni agli ID delle specifiche.

## 4. Verifica

Per ogni comportamento significativo associare almeno un test con input, risultato atteso e criterio di accettazione. La matrice di tracciabilità collega requisito, implementazione e test; i test possono coprire più requisiti. Distinguere test unitari, funzionali, regressioni ed estendibilità. Le prove di equivalenza non sostituiscono i test funzionali. Dopo refactoring, verificare API, CLI e risultati; ogni variazione intenzionale del comportamento va motivata nella specifica. Test saltati e dipendenze mancanti devono essere espliciti. Una nuova conoscenza specialistica deve poter essere verificata senza variazioni al codice, confrontando gli hash dei sorgenti interessati.

## 5. Classificazione diagnostica

Un motore riconosce situazioni ed evidenze; la politica stabilisce la severità. La libreria comune `ddta_diagnostics` accetta cataloghi e politiche specifici dei motori. Non decide il blocco operativo. Una classificazione mancante è un errore di configurazione con indicazione della voce da aggiungere, senza perdere le evidenze. I motori non devono dipendere dall’implementazione interna degli altri motori per utilizzare questo servizio.

## 6. Integrazione dei motori e sviluppo guidato

Gli adattatori rispettano il contratto versionato di ingresso e di uscita e il manifest di registrazione. Il Template Method `DDTAEngine.run()` è il percorso raccomandato per gli adattatori Python: si concretizza `analyze()` e si riusano le funzioni generali. Non si riscrive il motore specialistico per renderlo dipendente dall'editor. Il risultato è sottoposto a validazione runtime anche quando l'adattatore non usa la classe astratta. Si consultano la [guida di sviluppo dei motori](common/docs/DDTA_ENGINE_DEVELOPMENT.md) e il [catalogo dei servizi comuni](common/docs/DDTA_COMMON_SERVICES.md) prima di introdurre nuovi algoritmi generali.

Interfacce, esempi e test riducono le decisioni arbitrarie sia nello sviluppo umano sia nello sviluppo assistito da LLM; non sostituiscono la revisione del codice o la verifica funzionale. Un nuovo motore con ingressi supportati deve integrarsi per configurazione, senza riscrivere il coordinatore. La qualità del software serve a velocizzare integrazione, test e controllo degli errori; non giustifica estensioni speculative.

Negli script PowerShell di verifica preferire file Python dedicati alle istruzioni Python inline con virgolette annidate, per mantenere compatibilità con Windows PowerShell 5.1.
