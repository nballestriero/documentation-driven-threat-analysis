# Verifica integrazione SECURITY R1 — 04.1 (storico, superato da R2)

Questo rapporto descrive l’archivio R1 originale, precedente alla correzione Contract. Per le suite correnti vedere `REPORT_INTEGRATION_R2.md`.

Esecuzione locale su Linux, Python 3.13.5, RDFLib 7.5.0. Nessuna installazione Windows o prova dell'interfaccia grafica VS Code in questa sessione.

| Suite | Risultato |
|---|---|
| `review/verify.py` | 32/32 |
| `review/verify_r3.py` | 51/51 |
| `review/verify_r4.py` | 28/28 |
| `integration/test_stage041.py` | 16/16 |
| Suite preesistente `vscode-tool/tests` | 83 raccolti, 78 superati, 5 saltati, nessun errore o fallimento |

I cinque skip richiedono pySHACL reale, non disponibile nell'ambiente. Per la suite preesistente è stata utilizzata la copia candidata, con `DDTA_ONTOLOGY_TOOL` e `PYTHONPATH` impostati sui tool della stessa copia. I primi tentativi senza queste variabili non erano validi: la suite finale è stata rieseguita integralmente con l'ambiente corretto. I due log allegati riportano le esecuzioni finali. Le suite R2–R4 sono state rieseguite sulla sorgente R4.1 immutata, non sul futuro Security Engine.

## Esito 04.1

- Acquisizione di cinque moduli, due overlay e tre politiche, con provenienza verificata.
- Immutabilità e trasporto dell'artefatto tramite il protocollo esistente.
- Ricaricamento dei file di politica e delle dichiarazioni specialistiche.
- Errore di politica isolato da Contracts, Patterns e Vocabulary, verificati tramite worker reali.
- Configurazione solo puntuale senza pattern e disattivazione esplicita SECURITY.
- Rifiuto ID duplicati e dichiarazioni specialistiche errate.
- Suggerimenti effettivi via handler LSP: classi, relazione, goal, tipi di risorsa; nuovo goal, tipo, classe e relazione specialistica senza modifiche all'EditingService.

Baseline del pacchetto: 481 file su 481 identici a R4.1. Overlay: tre file server sostituiti esclusivamente nella copia, quattro nuovi file Python nel package di acquisizione. Il protocollo worker, il codice EditingService, i motori esistenti e le ontologie di riferimento della baseline rimangono invariati.

Non sono stati svolti: registrazione/realizzazione del Security Engine definitivo, proiezione delle sue diagnostiche, installazione VSIX, prove live VS Code su Windows. Nessun commit/push. Nessuna nuova funzionalità ontologica o Threat Modeling.
