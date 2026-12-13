# DDTA — Integrazione della conoscenza esterna

**Stato:** candidato; ripresa dei mapping R2–R6, non nuovo motore di threat modeling.

## MAP-01 — Identità e responsabilità

DDTA mantiene goal propri. L'allineamento esterno non è `owl:sameAs`, `owl:equivalentClass` o un nuovo tipo funzionale. Le fonti restano immutate; i mapping si dichiarano una volta. Il progettista usa normalmente Encryption e il pattern deriva dalla descrizione CORE. La caratterizzazione Encryption da sola non equivale a MessageEncryption: il pattern di trasmissione rende candidata la tecnica; il riconoscimento non dimostra l'efficacia.

## MAP-02 — Percorsi recuperati

| Fonte | Contributo recuperato |
|---|---|
| Herzog | Confidentiality e Integrity sono individui Goal; Encryption è una classe di contromisura. I collegamenti sono allineamenti, non equivalenze. |
| OdTM | CWE-311 → CAPEC-158 → ATTCK-T1040 mediante `isRefToCAPEC` e `isRefToATTCK`. |
| D3FEND | M1041 `related` DiskEncryption, FileEncryption, EncryptedTunnels, MessageEncryption. Non esiste il collegamento diretto T1040→M1041 nel file verificato. |
| Supplemento R2 | T1040→M1041 trascritto da ATT&CK, provenienza nel TTL storico. Non riconvalidato online nella consegna attuale. |

Il passaggio dal goal alla debolezza è candidato e contestuale: CWE-311 è una possibile debolezza relativa alla mancata cifratura di dati sensibili. Non dedurre una vulnerabilità dalla sola assenza di un effetto nel modello. Non tutte le fonti offrono lo stesso percorso. Il collegamento `related` non è una dimostrazione di mitigazione. Le tecniche correlate possono richiedere condizioni diverse; non sono automaticamente applicabili al caso.

## MAP-03 — File e attivazione

`ALIGNMENTS.ttl` usa i goal DDTA candidati e conserva le IRI originali. I file precedenti sono conservati in `previous-mappings/` senza riscriverli; sono evidenza storica, non un secondo vocabolario normativo da caricare tutto insieme. Per la catena minimale si può usare `ALIGNMENTS.ttl`, `previous-mappings/ATTACK_SUPPLEMENT.ttl` e i grafi esterni. Le dichiarazioni di applicabilità e riconoscimento R2–R6 restano da riallineare prima del caricamento operativo. Nessuna dipendenza obbligatoria dalle ontologie esterne.

La prima versione non implementa l'intera esplorazione generica delle fonti. Riutilizza la conoscenza e rende esplicita la provenienza. Il manifest di verifica riporta gli hash delle copie incluse.

## MAP-04 — Consultazione della catena recuperata

`EXTERNAL_CHAIN.rq` è una query dimostrativa di consultazione, non un nuovo engine: usa i predicati delle fonti già selezionate e il supplemento storico. Restituisce due candidati (MessageEncryption, EncryptedTunnels) per il goal e il contesto dichiarati nella mapping TransitGap. Non implica applicabilità o adozione. Se manca un arco, questa query non restituisce la catena completa; un futuro servizio dovrà conservare anche i contributi parziali, come faceva il pilot R6. Non si introduce oggi tale servizio nel repository.
