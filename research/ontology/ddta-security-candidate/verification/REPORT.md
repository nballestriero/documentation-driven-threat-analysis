# Verifica mirata della revisione R2

Esito: **32/32** controlli riusciti. Python e RDFLib effettivamente utilizzati: verificare versioni nell'ambiente locale.

- Generatore originale: 27 classi complessive (24 baseline, ResourceType, SecurityGoal, SecurityEffect), 58 object property complessive, 14 datatype property.
- DATA, PROCESS, CRYPTOGRAPHY generati byte-identici rispetto alla baseline. CORE additivo.
- 481/481 file baseline confrontati byte per byte con l'archivio R1; nessuna modifica.
- Materializzatore originale: applicazione e rimozione dichiarata degli effetti, ereditarietà contestuale. Comparatore originale: target Encryption risolto anche per specializzazione. Non è verifica della terminazione concreta.
- La sostituzione del tipo di tunnel lascia il goal richiesto e rimuove il contributo contestuale riconosciuto.
- Configurazione OCR: 4 punti, targa: 10 punti. Controprove: ordine senza contratto, derivazione mancante, canale ricevente mancante, più canali e più contenuti per accesso.
- Query storica sulle fonti esterne: MessageEncryption e EncryptedTunnels, candidati. Nessun aggiornamento web.

Le nuove cardinalità DATA sono documentali e controllate soltanto dal verificatore mirato; le shape normative, la guida grafica e il caricamento automatico degli overlay restano da aggiornare. L'analisi di percorsi è circoscritta a elementi radice, precedenza esplicita, singolo canale, accessi univoci e realizzazione a singolo Step; non gestisce genericamente alternative, cicli, ambiguità globali, componenti annidati o esecuzioni. Non si presume preservazione dopo trasformazioni arbitrarie. Non è una validazione SHACL completa né una suite di regressione completa.

Vedere RESULTS.json e VERIFY.log per l'evidenza eseguibile; le suite storiche si trovano nel pacchetto R1 archiviato.
