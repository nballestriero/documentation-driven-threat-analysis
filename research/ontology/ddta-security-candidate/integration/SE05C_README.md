# SE-05C — Osservazioni diagnostiche del Security Engine

Baseline: SE-05B R1, 253 test in 20 suite verificati su Windows.
Questo delta non modifica il valutatore, le ontologie, i servizi comuni,
il protocollo o il Language Server. Aggiunge un adattamento delle osservazioni
esistenti (DG-EVD, DG-CLS) e otto prove di integrazione.

## API e compatibilità

`diagnose(project, result, policy_source=policy, include_analysis_issues=True)`
restituisce i finding dei SecurityGoal e le osservazioni del motore nello stesso
EngineResult v1. Il default False conserva il comportamento SE-05A; il worker
SE-07 dovrà selezionare esplicitamente True. `collect_observations(project,
result)` restituisce le sole osservazioni non classificate. Il grafo asserito
è usato soltanto per identificare risorse realmente dichiarate.

| Codice | Origine | Design | Review |
| --- | --- | --- | --- |
| SEC-ANALYSIS-AMBIGUOUS | issues: ambiguous | warning | warning |
| SEC-ANALYSIS-UNRESOLVED | issues: unresolved | warning | warning |
| SEC-ANALYSIS-UNSUPPORTED | issues: unsupported | information | warning |
| SEC-ACCESS-CONTENT-COUNT | accessIssues: access-content-count | warning | warning |
| SEC-ACCESS-CONTRACT-UNRESOLVED | accessIssues: access-contract-unresolved | warning | warning |
| SEC-PATH-INCOMPLETE | topologyIssues / incomplete path reason | information | warning |
| SEC-FUNCTIONAL-LIMITATION | specific functionalUse limitations | information | warning |

Le severità sono proposte iniziali esterne, modificabili mediante le politiche
YAML. Un codice non classificato segue il comportamento DG-CLS esistente.
L'adattatore non interpreta una risoluzione ambigua o incompleta come una
vulnerabilità, né distingue automaticamente la causa documentale dalla causa
algoritmica. La ragione originale resta nell'attributo observation.

## Provenienza e limiti

Le osservazioni di modello, locali e delle ipotesi funzionali rimangono
separate. I finding di percorso conservano pathId, steps, branches,
feasibility; quelli derivanti dall'ipotesi funzionale conservano anche
assumptions e runtimeEffectState. I limiti funzionali senza ipotesi mantengono
runtimeEffectState unknown. Le ragioni di topologia già rappresentate da
percorsi incompleti non vengono ripetute come finding globali. I limiti
funzionali espliciti adattati sono incomplete-or-residual-path,
non-unique-functional-occurrences e
functional-precedence-not-aligned-with-call-order. Le avvertenze generali
sul profilo, noMatch, le omissioni di scope e gli stati runtime ignoti non
sono nuovi finding. Non si deduce una relazione mancante dalle sole assenze.

Per le osservazioni di regola, la prima ancora è la funzione o risorsa
asserita associata alla regola, quando presente; le altre risorse asserite
sono contesto. Per gli accessi si usa lo step, per la topologia il processo
o l'ultimo step del prefisso, per i limiti funzionali gli step di invocazione.
Non vengono inventati riferimenti RDF o coordinate; senza risorsa asserita
l'osservazione resta priva di ancora. I finding dei goal restano invariati.
La localizzazione generica è stata verificata in SE-05B; questa suite
verifica il contratto comune, non una nuova prova completa di pubblicazione
LSP per ogni nuovo codice. Errori di caricamento/validazione che interrompono
l'analisi non vengono intercettati da questo adattatore post-analisi.

## Verifica

`python -B integration/test_se05c.py` sul candidato ricostruito esegue otto
prove: ambiguità, risoluzione non ottenuta, osservazione senza ancora,
accesso locale, prefisso incompleto, processo senza ingresso, limite
funzionale, politiche e compatibilità. Gli otto test sono passati localmente.
Regressione cumulativa attesa: 261 test in 21 suite; da completare su Windows.
