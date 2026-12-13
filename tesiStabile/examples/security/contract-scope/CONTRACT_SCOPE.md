# DDTA — Ambito di goal ed effetti: Contract e ContractElement

Integration R2 — correzione approvata. Non si introduce alcuna classe o relazione OWL. Si estende il dominio ammesso di `security:requiresGoal` al `ddta:Contract`. `security:referenceTarget` ammetteva già entrambi gli ambiti.

## Requisiti distinti

La specifica funzionale descrive le informazioni previste, non un oggetto dati runtime. Un Contract rappresenta la specifica dell'insieme informativo; un ContractElement rappresenta una sua parte (anche composta). Il progettista può richiedere un goal su uno o entrambi, senza che una dichiarazione produca l'altra.

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix security: <https://w3id.org/ddta/security#> .
@prefix ex: <urn:ddta:example:message:> .

ex:MessageContract a ddta:Contract ;
    ddta:hasContractElement ex:Header, ex:Body ;
    security:requiresGoal security:Integrity .
ex:Header a ddta:ContractElement .
ex:Body a ddta:ContractElement ;
    security:requiresGoal security:Confidentiality .
```

L'integrità richiesta all'insieme non equivale a due requisiti isolati sulle parti. La confidenzialità del Body non è automaticamente richiesta all'Header. Questa è una distinzione normativa di authoring, non una deduzione sulla tecnologia impiegata. La firma dell'insieme o la protezione del solo contenuto andranno caratterizzate dall'autore della conoscenza specialistica, indicando il target esplicito di riferimento.

## Esempio verificabile sulla targa

`CONTRACT_GOAL.ttl` aggiunge il goal al Contract `PlateTransitContract` di una variante scelta in `../plate-gate/`. Il goal già presente sul `PlateTransitPayload` rimane indipendente. Non unire le quattro varianti del progetto.

```mermaid
flowchart LR
    A[Funzione applicante] --> C[Contract di output]
    C --> E[ContractElement]
    C -. requisito proprio .-> G[SecurityGoal]
    E -. requisito proprio .-> H[SecurityGoal]
```

*Schema generato da ChatGPT; non è il rendering normativo DDTA.*

La suite `review/verify_r3.py` usa i contratti e il comparatore originali. Distingue:

| Caso | Esito previsto nell'adattatore di revisione |
|---|---|
| Effetto dichiarato su elemento | L'effetto è riconosciuto sull'elemento, non automaticamente sul Contract |
| Effetto dichiarato sull'intero output, corrispondenza completa | Il binding identifica il Contract, non l'elemento |
| Singola radice e stesso Contract esplicito lungo il percorso | Continuità del contributo aggregato riconosciuta nel profilo lineare |
| Output con una parte aggiunta senza corrispondenza | Nessun binding completo dell'output aggregato |
| Due radici, corrispondenza locale completa (fixture sintetica) | Effetto aggregato riconosciuto alla porta di output, non distribuito ai singoli elementi |
| Percorso di una sola radice di un contratto a più radici | Copertura aggregata al transito indeterminata |
| Contesto protetto sul transito univoco a singola radice | Contributo contestuale locale riconosciuto anche per il Contract condiviso |

Le prove che cambiano `referenceTarget` lo fanno su una copia temporanea della conoscenza, non cambiano l'overlay CRYPTOGRAPHY normativo candidato. I risultati sono in `verification/R3_RESULTS.json`. In particolare `contract_observations` è separato dagli `effects` dell'elemento; `contract_unresolved` e `pending_contract_requirements` rendono espliciti i limiti dell'analisi. Un contributo riconosciuto non è una garanzia assoluta di sicurezza.

## Limiti

La propagazione aggregata generale, il binding di rimozione aggregato, i percorsi composti e la semantica della firma reale sono ancora da qualificare nella tappa 04.2 e nei test del motore. Un risultato `unresolved` non è una verifica superata. Nessuna relazione di copia è introdotta. Le politiche R4 continuano a valutare i ruoli informativi che dichiarano; non vengono trasformate automaticamente in politiche sull'intero Contract.
