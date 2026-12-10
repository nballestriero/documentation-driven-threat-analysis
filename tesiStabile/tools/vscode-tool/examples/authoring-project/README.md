# DDTA — Collaudo di authoring e validazione

Esempio permanente di preparazione, non un progetto normativo. `prepare.py` genera una copia modificabile esterna a `tesiStabile` usando le ontologie e gli esempi correnti. Il progetto risultante è intenzionalmente didattico: può contenere divergenze. Le shape CORE sono in modalità **candidate**; i pattern proposti sono abilitati esplicitamente. Non si tratta di certificazione della sicurezza o della conoscenza normativa.

## Avvio e prima prova

Aprire la cartella generata in una sessione VS Code DDTA isolata (vedere la guida di utilizzo). Non usare `DDTA: Check Test Session`, riservato al diverso esempio measurement-demo. Aprire `model/probe.ttl`, poi eseguire `DDTA: Analyze Entire Project` dalla Command Palette (`Ctrl+Shift+P`). Verificare che i quattro motori risultino `completed` nel report e che `knowledgeComponents` non contenga errori. Il report JSON è accanto al Markdown. Annotare anche `projectionComplete` per SHACL. Non confondere `completed` con conformità del modello.

## Esercizi progressivi (ripristinare ogni modifica prima del successivo)

| ID | Azione | Risultato atteso da verificare |
|---|---|---|
| T01–02 | Aprire il progetto, controllare `activeModules` nel report | CORE e CRYPTOGRAPHY attivi |
| T03 | In `probe.ttl`, aggiungere in fondo `ex:New a d:` e usare Ctrl+Space | Classi DDTA, tra cui `Function` |
| T04 | Completare `ex:New a d:Function ; d:` | Proprietà compatibili, es. `hasOutputContract` |
| T05 | Scrivere `ex:New a d:Function ; d:hasOutputContract ex:Out` **senza punto finale**, Ctrl+Space con cursore dopo `Out`; ripetere prima del punto in `ex:Out.` | `ex:Output` suggerito in entrambi i casi; nel primo la diagnostica sintattica può restare fino al completamento |
| T06 | Hover su `d:Function` | Descrizione ontologica, se dichiarata |
| T07 | Rimuovere il punto finale di `probe.ttl`, senza salvare | Errore sintattico; analisi completa non dichiarata valida; ripristinare |
| T08 | Cambiare `d:Function` in `d:Functoin` in `probe.ttl` | Diagnostica Vocabulary sul termine sconosciuto; ripristinare |
| T09 | Aggiungere un secondo output a Probe: `d:hasOutputContract ex:Output, ex:Other .` (sostituire il valore esistente; dichiarare `ex:Other a d:Contract .`) | Vincolo maxCount sul secondo output; ripristinare |
| T10 | In `contracts.ttl`, cambiare `crypto:Ciphertext` di `ex:CipherA` in `crypto:Plaintext` | Divergenza Contracts; ripristinare e verificare scomparsa della specifica divergenza |
| T11 | Report: cercare `PAT-COMM-01` e `PAT-CRYPTO-TRANSMISSION-01`; poi in `transmission.ttl` sostituire `ex:DestinationData a ddta:ContractElement ; ddta:isDerivedFrom ex:TransmittedData .` con `ex:DestinationData a ddta:ContractElement .` | Un match iniziale per ciascuno, poi zero; ripristinare |
| T12–13 | Durante T08 o T10, aggiungere una riga vuota prima della dichiarazione errata, senza salvare | La posizione segue il termine; ripristinare e verificare aggiornamento dopo il debounce |
| T14–15 | Cambiare `crypto:Ciphertext` in `crypto:Plaintext` nel blocco di `characterization.md`, senza salvare | Il modello distribuito TTL/Markdown viene rianalizzato, il match specializzato deve sparire; ripristinare |
| T16 | `DDTA: Disable Contracts`, poi `DDTA: Enable Contracts`; per gli altri motori modificare `enabled` nel profilo e riavviare la finestra | Il motore disabilitato non produce nuove diagnostiche; gli altri restano indipendenti |
| T17 | `DDTA: Analyze Entire Project` | Report JSON e Markdown fuori dal progetto, con i quattro stati |
| T18 | Aggiungere una scheda nel catalogo `normative/patterns/DDTA_COMMUNICATION_PATTERNS.md` e il relativo TTL conforme allo standard `DDTA_PATTERNS.md`; salvare e usare `DDTA: Reload Knowledge` | Il nuovo pattern compare nel report senza modifiche Python; eliminare la prova e ricaricare |

Le prove T03–06 sono manuali e i suggerimenti dipendono dalla posizione del cursore. Dopo aver provato una dichiarazione incompleta, annullarla. Per le prove non salvate attendere il completamento dell'analisi: i motori lavorano in processi separati. I match Patterns non sono warning; consultare il report, non soltanto Problems. Le modifiche dei cataloghi e delle ontologie attive richiedono salvataggio e, secondo il tipo di configurazione, ricaricamento o riavvio. La piena assistenza all'authoring YAML delle ontologie non è ancora implementata; per questo si usa il generatore Ontology Tool.

Durante il collaudo annotare esito, messaggio, file/riga e comportamento osservato. Non trasformare i risultati attesi in risultati verificati senza eseguire il caso nell'editor.
