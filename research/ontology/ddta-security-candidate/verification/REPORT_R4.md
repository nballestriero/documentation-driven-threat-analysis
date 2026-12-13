# R4 — verifiche delle politiche

- 28/28 verifiche R4; 32/32 R2; 51/51 R3 (111/111 criteri mirati).
- Quattro configurazioni senza `requiresGoal` puntuale nella copia di analisi: originale non coperta, cifratura, tunnel e doppia protezione riconosciute al transito.
- Due politiche: tutti gli scambi e coppia A→B; entrambe riconoscono automaticamente il nuovo StatusChannel non protetto. Sostituzione del suo tipo con EncryptedChannel: copertura riconosciuta.
- Filtro per porte specifiche, selezione di tutte le coppie documentate, assenza di confini e comunicazioni (no-match), canale ambiguo (unresolved).
- `path` include gli estremi: tunnel da solo non copre tutti i punti. PAT-COMM-01 originale: 7 punti coperti dal risultato di Encryption all'input di Decryption; assenza di match nel caso semplice non è conformità.
- Quattro dichiarazioni invalide respinte. Nessun cambiamento del grafo di progetto durante la valutazione.
- 481/481 file baseline identici a R3 (SHA-256, esclusi cache Python generati durante le prove). Nessuna modifica alle definizioni OWL; in SECURITY è stata aggiunta solo una sezione testuale.

`R4_RESULTS.json` contiene binding, evidenze e risultati effettivi. Le tre suite sono state eseguite nella copia estratta prima della creazione dello ZIP. Non costituiscono una qualifica completa del framework. R4 è un consumatore di revisione, non il Security Engine integrato. Non è stato eseguito VS Code. Perimetro e limiti in DDTA_SECURITY_POLICIES.md.
