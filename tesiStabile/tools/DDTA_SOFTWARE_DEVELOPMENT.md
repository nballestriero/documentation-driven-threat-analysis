# DDTA — Guida allo sviluppo software

## 1. Principi

I motori sono indipendenti dall’editor e specializzati per capacità di elaborazione, non per dominio ontologico. Un motore può usare più ontologie; una ontologia può servire più motori. Nuova conoscenza conforme allo standard deve essere acquisibile senza modificare i motori. Nuove capacità di elaborazione possono richiedere un modulo software distinto. L’editor coordina i moduli abilitati; non duplica gli algoritmi. L’isolamento di eventuali processi e la configurazione editor sono responsabilità dell’infrastruttura di integrazione, non dei motori. Un modulo può essere utilizzato tramite la sua API senza gli altri motori non necessari.

## 2. Documentazione

Per ogni componente significativo mantenere una specifica `<COMPONENT>.md`, una guida `<COMPONENT>_USAGE.md` per l’interfaccia esterna e una guida `<COMPONENT>_INTERNALS.md` per lo studio del codice e la manutenzione. La specifica è l’autorità sui comportamenti, la guida esterna mostra installazione e input/output, la guida interna descrive responsabilità, tipi, algoritmi, flussi, scelte e limiti. Le guide usano testo al presente, senza riferimenti a fasi di sviluppo o a contesti accademici specifici. Le versioni appartengono ai metadati e ai registri delle modifiche. I diagrammi Mermaid di architettura software sono distinti dai diagrammi ontologici generati dal renderer; attribuire esplicitamente le figure generate da ChatGPT.

## 3. Convenzioni Python

Adottare [PEP 8](https://peps.python.org/pep-0008/), [PEP 257](https://peps.python.org/pep-0257/) e [PEP 484](https://peps.python.org/pep-0484/) con docstring in stile Google (`Args`, `Returns`, `Raises`, `Notes`, `References`, quando pertinenti). I tipi descrivono le interfacce e i dati, non sostituiscono la validazione runtime. Documentare le API pubbliche e le funzioni interne significative, gli effetti collaterali e le precondizioni. Commentare le scelte non ovvie, non le istruzioni banali. Usare nomi significativi e responsabilità limitate; evitare dipendenze circolari, copie di algoritmi e astrazioni prive di utilità. Preferire piccole funzioni testabili senza frammentare artificialmente algoritmi coesi. I riferimenti in docstring e commenti collegano le funzioni agli ID delle specifiche.

## 4. Verifica

Per ogni comportamento significativo associare almeno un test con input, risultato atteso e criterio di accettazione. La matrice di tracciabilità collega requisito, implementazione e test; i test possono coprire più requisiti. Distinguere test unitari, funzionali, regressioni ed estendibilità. Le prove di equivalenza non sostituiscono i test funzionali. Dopo refactoring, verificare API, CLI e risultati; ogni variazione intenzionale del comportamento va motivata nella specifica. Test saltati e dipendenze mancanti devono essere espliciti. Una nuova conoscenza specialistica deve poter essere verificata senza variazioni al codice, confrontando gli hash dei sorgenti interessati.

## 5. Classificazione diagnostica

Un motore riconosce situazioni ed evidenze; la politica stabilisce la severità. La libreria comune `ddta_diagnostics` accetta cataloghi e politiche specifici dei motori. Non decide il blocco operativo. Una classificazione mancante è un errore di configurazione con indicazione della voce da aggiungere, senza perdere le evidenze. I motori non devono dipendere dall’implementazione interna degli altri motori per utilizzare questo servizio.
