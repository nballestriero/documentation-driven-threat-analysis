# DDTA — CRYPTOGRAPHY / SECURITY

Overlay candidato, caricato solo con SECURITY. Non si modifica il vocabolario CRYPTOGRAPHY stabile. La funzione Encryption introduce l'effetto di confidenzialità sul ruolo EncryptionReferenceResult del contratto generale EncryptionReferenceOutput. Le specializzazioni lo ereditano. Il comparatore originale in modalità explicit risolve il ruolo generale anche per una funzione più specializzata. Decryption dichiara la rimozione dello stesso effetto; la sola inferenza non individua ancora il layer concreto da terminare. Non si aggiungono contratti o pattern crittografici. Signing è già un FunctionType ma non possiede un contratto di riferimento stabile: rinviamo la dichiarazione puntuale del suo target, senza attribuire una proprietà a tutti gli output indiscriminatamente. Il caricamento automatico dell'overlay nel KnowledgeContext resta da integrare.

## R3 — conformità allo standard specialistico

L'overlay già presente in R2 è conforme a SEC-EXT-01–07, verificato sul grafo base generato. La conoscenza specialistica è aggiuntiva, senza riscrivere gli individui CORE/CRYPTOGRAPHY. L'analisi del percorso targa risolve EncryptionReferenceResult e, nel caso lineare univoco, riconosce Decryption come rimozione dell'effetto. Signing resta fuori da questa prima dichiarazione perché manca il suo contratto di riferimento. La firma non è confusa con un effetto sull'intero output. Il progettista non asserisce alcun effetto.

## SEC-07 — Copertura dichiarata (candidata)

L’overlay dichiara `security:hasCoverageSemantics security:IncludedDescendants`
sull’effetto EncryptionEffect. Il significato è la copertura ricorsiva degli
elementi effettivamente inclusi nel risultato cifrato, non di eventuali
metadati esterni. Se una specializzazione descrive una cifratura selettiva,
il target deve identificare precisamente la struttura cifrata; non si applica
la semantica a un contratto più ampio. La dichiarazione è validata, ma le
coperture derivate non sono ancora prodotte dall’interprete. La firma rimane
esempio didattico finché non è disponibile il suo contratto di riferimento.
