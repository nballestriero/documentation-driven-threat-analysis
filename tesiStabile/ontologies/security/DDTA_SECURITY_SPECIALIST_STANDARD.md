# DDTA — Standard per la conoscenza specialistica SECURITY

**Revisione R3 — regole di authoring approvate concettualmente, schema candidato all'integrazione.**

Il modello descrive una specifica funzionale, non una traccia di esecuzione. Un ContractElement identifica l'informazione prevista, non un oggetto dati runtime. La caratterizzazione specialistica indica il comportamento ideale della funzione o della risorsa. DDTA definisce lo standard; l'autore di una nuova ontologia fornisce la conoscenza scientifica di dominio; il progettista usa le caratterizzazioni e può aggiungere goal richiesti. Non introduce dichiarazioni di effetto nei singoli progetti.

## 1. Artefatti e attivazione

Una specializzazione DDTA segue già lo standard delle schede, dei contratti e dei pattern. Se aggiunge conoscenza SECURITY, fornisce un overlay Turtle con IRI stabili, documentazione del significato e casi di accettazione. L'overlay fa riferimento alle entità già definite e alle relazioni SECURITY; non ridefinisce CORE o le ontologie esterne e non introduce un linguaggio alternativo per gli effetti. Nella revisione il caricamento è esplicito, non ancora automatico tramite KnowledgeContext. L'Ontology Tool verifica e genera le schede base; l'overlay è controllato dal validatore generale `review/specialist.py` sul grafo delle dichiarazioni prima dell'inferenza.

L'assenza di dichiarazioni SECURITY in una specializzazione è ammessa. Non significa che la tecnica sia insicura; significa che non è disponibile quella conoscenza. Un nuovo goal può essere aggiunto come individuo di SecurityGoal. Le regole di analisi non dipendono dal nome del goal.

## 2. Regole di conformità

| ID | Vincolo | Verifica R3 |
|---|---|---|
| SEC-EXT-01 | Un SecurityEffect è un individuo con IRI stabile. `hasGoal` e `referenceTarget` sono campi di SecurityEffect; le relazioni SECURITY usate devono appartenere al vocabolario corrente. | Validatore generale |
| SEC-EXT-02 | Ogni effetto individua un solo SecurityGoal dichiarato. Più goal si esprimono mediante più effetti, mantenendo distinte le identità. | Validatore generale |
| SEC-EXT-03 | Ogni effetto identifica un solo target, un Contract di output di riferimento o un ContractElement (anche composto) appartenente a esso. Il target deve risolversi univocamente per il tipo che applica l'effetto, anche considerando i suoi tipi generali. Non può essere un elemento esclusivamente di input. Una ricorrenza ambigua o una composizione ciclica è rifiutata. | Validatore generale |
| SEC-EXT-04 | `appliesEffect` e `removesEffect` nelle conoscenze sono asserite su FunctionType e puntano a SecurityEffect dichiarati; ogni effetto ha almeno un tipo applicante. Le asserzioni sulle funzioni concrete sono dedotte. | Validatore generale + materializzatore |
| SEC-EXT-05 | Nel perimetro iniziale la rimozione è dichiarata su un tipo inverso compatibile con un tipo che applica l'effetto, mediante `isInverseFunctionOf`. Si indica l'effetto specifico, mai il solo goal. Non si presume che tutte le funzioni inverse rimuovano tutti gli effetti. La dichiarazione non identifica da sola la singola operazione concreta inversa. | Validatore generale + verifica del percorso |
| SEC-EXT-06 | `protectsGoal` è dichiarata su ResourceType e punta a un goal esistente. La risorsa concreta eredita il contributo; questo non viene attribuito alla rappresentazione del dato. | Validatore generale + materializzatore |
| SEC-EXT-07 | Il progettista usa `requiresGoal` su entità ammesse dalle schede, zero o più goal; per i dati contrattuali usa Contract o ContractElement. I goal richiesti non si distribuiscono né si aggregano automaticamente tra Contract ed elementi. Gli effetti seguono SEC-EXT-09. Non asserisce SecurityEffect, `appliesEffect`, `removesEffect`, `protectsGoal`, `hasGoal` o `referenceTarget` nel progetto. | Validatore generale |
| SEC-EXT-08 | Una nuova specializzazione conforme deve poter fornire nuovi goal ed effetti senza modifiche al codice di inferenza e analisi. | Fixture indipendente, eseguita senza CRYPTOGRAPHY |

I vincoli sono applicati nella revisione a grafi RDF asseriti. Le shape SHACL normative e il caricamento automatico nel Language Server rimangono da integrare. La validazione controlla struttura e coerenza dichiarativa, non la verità scientifica della caratterizzazione.

## 3. Dichiarazione specialistica minima

Esempio effettivo in `../cryptography/CRYPTOGRAPHY_SECURITY.ttl`:

```turtle
crypto:Encryption security:appliesEffect cs:EncryptionEffect .
cs:EncryptionEffect a security:SecurityEffect ;
    security:hasGoal security:Confidentiality ;
    security:referenceTarget crypto:EncryptionReferenceResult .
crypto:Decryption security:removesEffect cs:EncryptionEffect .
```

Il tipo Decryption possiede già la dichiarazione di funzione inversa in CRYPTOGRAPHY. Le specializzazioni di Encryption ereditano l'effetto attraverso le catene esistenti. Non si cambia il contratto di riferimento. Se l'effetto riguarda tutto l'output, `referenceTarget` può essere il contratto di riferimento stesso: la garanzia riguarda il risultato complessivo, non ogni parte isolatamente. La revisione Integration R2 conserva il target Contract separato dai suoi elementi, anche quando ha una sola radice. Il caso lineare a radice singola è seguito quando il medesimo Contract è esplicitamente condiviso. Il binding locale dell’output intero richiede corrispondenze complete e univoche; il trasporto aggregato multi-radice resta da qualificare nel motore definitivo. Non vi è distribuzione implicita; SEC-EXT-09 disciplina la copertura dichiarata.

Una caratterizzazione di contesto usa invece `protectsGoal`. Esempio effettivo in `../../examples/CONTEXT_TYPES.ttl`:

```turtle
ex:ProtectedTransit a ddta:ResourceType ;
    sec:protectsGoal sec:Confidentiality .
ex:EncryptedChannel a ddta:ResourceType ;
    ddta:specializesResourceType ex:ProtectedTransit .
```

Non sono introdotti nuovi costrutti SECURITY per copia, trasferimento, ingresso/uscita del tunnel. Il percorso si ricava dalla documentazione funzionale e operativa esistente. Uno store che contiene blob cifrati non è necessariamente una risorsa che fornisce una propria protezione.

## 4. Inferenza e controlli distinti

1. Il materializzatore esistente acquisisce le relazioni attraverso `hasFunctionType`, `specializesFunctionType`, `hasResourceType`, `specializesResourceType` e le catene SECURITY.
2. Il Contracts Engine, in modalità explicit sul contratto generale pertinente, individua il target concreto. Una corrispondenza ambigua o assente non viene inventata. Le diagnostiche rimangono separate dagli effetti ideali. Il Pattern Engine continua a fornire il materializzatore e, per altri casi, il riconoscimento delle strutture; R3 riusa il proiettore lineare R2 per seguire i percorsi.
3. L'analisi identifica le occorrenze della rappresentazione prevista lungo il percorso. Una trasformazione non caratterizzata non autorizza la preservazione delle protezioni. Nel caso inverso univoco, un effetto rimosso non è attribuito al risultato. La copertura contestuale vale solo nell'occorrenza di transito o permanenza considerata.
4. Il confronto con il goal richiesto è locale all'entità e all'occorrenza analizzata. Il goal del canale non viene coperto da una proprietà del solo payload. Un goal sul payload è controllato in tutte le sue occorrenze del percorso; il tunnel da solo copre il transito, non le occorrenze esterne. I goal non sono propagati automaticamente a nuovi elementi derivati.
5. Quando il goal richiesto non ha contributi riconosciuti, si segnala la lacuna nel modello corrente. Per il caso di transito si riutilizza la query di consultazione esterna già presente; le tecniche sono candidate, non dimostrazioni di applicabilità o mitigazione.

## 5. Procedura di verifica per un integratore

Dalla radice del pacchetto:

```powershell
python .\review\verify_r3.py --validate-extension .\examples\extension\OTHER_KNOWLEDGE.ttl
python .\review\verify_r3.py
```

Il primo comando restituisce la lista delle diagnostiche (lista vuota se conforme al profilo, codice di uscita 0); è possibile ripetere `--validate-extension` per più file. Per verificare la propria estensione, sostituire i percorsi con quelli dell'overlay e dei suoi riferimenti. Il secondo esegue i casi targa, le controprove sulle dichiarazioni e il caso sintetico con un nuovo goal, senza caricare CRYPTOGRAPHY. Non modifica gli input.

Il profilo R3 non è ancora una qualificazione generale del framework. Non risolve percorsi arbitrari, firme, più protezioni identiche annidate o più output aggregati, e non dimostra l'efficacia di implementazioni. Il dominio sintetico dimostra estendibilità per la semantica già supportata, non la valutabilità di ogni possibile goal nuovo. Nessun nuovo motore specifico per un dominio è stato introdotto.


## SEC-EXT-09 — Copertura dichiarata dall’esperto

`hasCoverageSemantics` è facoltativa (0..1), riservata alla conoscenza specialistica,
con soggetto SecurityEffect e oggetto individuo dichiarato di CoverageSemantics
con IRI stabile. Un modo nuovo è conoscenza valida ma non implica supporto
operativo. In assenza di dichiarazione non si deducono coperture derivate.
Il validatore controlla la forma, non dimostra l'effettiva inclusione dei dati
nella rappresentazione. Vedere SEC-07 e la guida generale di authoring.
