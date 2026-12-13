# Verifica R3 — standard e analisi targa (aggiornata in Integration R2)

## Risultati

- 32/32 criteri R2 rieseguiti con `python review/verify.py`.
- 61/61 criteri della suite R3 aggiornata con `python review/verify_r3.py` (erano 51 in Integration R1).
- Quattro configurazioni: 0+0, 1+0, 0+1, 1+1 contributi di rappresentazione e contestuali al transito. Percorso unico da store al risultato, 10 punti senza cifratura e 14 con cifratura.
- Dichiarazioni non conformi respinte: goal assente, doppio, sconosciuto; target di input; effetto ignoto; inversa assente; tipo di risorsa errato; goal di contesto sconosciuto; effetto orfano; predicato SECURITY inesistente; composizione di riferimento ciclica; dichiarazione manuale di effetto nel progetto; goal di progetto sconosciuto. Il goal sul Contract è ora ammesso, non più una controprova negativa.
- Ereditarietà del tipo specializzato, caso output intero con singolo elemento radice, mantenendo distinto il target Contract, output incompatibile con diagnostica originale, analisi anche senza goal, rimozione della protezione nel caso inverso univoco.
- Fixture indipendente con nuovo goal, tipi, contratto ed effetto: generazione e analisi senza modulo CRYPTOGRAPHY, stesso codice.
- Rilevamento della perdita del tunnel senza perdita del goal; permanenza della protezione applicativa se presente. Goal del canale non coperto dalla sola cifratura del payload.
- Consultazione della catena esterna storica in caso di lacuna al transito: MessageEncryption, EncryptedTunnels. Nessuna nuova verifica online delle fonti.

Le verifiche effettive sono in `R3_RESULTS.json`, `R3_VERIFY.log` e `RESULTS.json` (R2). Sono criteri mirati, non una certificazione del software o dell'efficacia della cifratura. Non sono state rieseguite tutte le suite storiche o l'intera suite della baseline. Il validatore è Python generico, non un'integrazione SHACL qualificata; non sono stati modificati i motori stabili. Gli overlay sono caricati esplicitamente. Non viene verificata l'intera esecuzione del sistema, né la gestione delle chiavi. Il proiettore è limitato ai percorsi lineari univoci e ai target radice risolti; i casi di protezione composita, più output aggregati, store in percorsi arbitrari, cicli e alternative rimangono fuori dal perimetro. La mancata copertura riconosciuta non dimostra assenza reale di protezioni.

Integrità: 481/481 file baseline identici byte per byte rispetto allo ZIP R2; nessuna modifica a CORE, PROCESS, DATA o CRYPTOGRAPHY nella copia stabile.

## Correzione Integration R2

Verifiche aggiunte/aggiornate: ammissione di requiresGoal sul Contract; non promozione di un effetto di elemento al Contract e non distribuzione dell'effetto del Contract agli elementi; assenza di propagazione implicita dei requisiti anche dopo materializzazione; esclusione dell'output aggregato se esiste una parte concreta non corrispondente; protezione contestuale locale su un Contract univocamente condiviso; binding dell'intero output a due radici nel caso sintetico e risultato indeterminato sul percorso parziale. Le dichiarazioni di rimozione aggregate sono ammesse, ma la loro risoluzione lungo percorsi generali non è qualificata in questo adattatore. I risultati correnti sono quelli del log e del JSON rigenerati.
