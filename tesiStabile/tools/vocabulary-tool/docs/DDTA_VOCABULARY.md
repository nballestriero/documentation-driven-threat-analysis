# DDTA — Registro e controllo del vocabolario

## 1. Responsabilità

Il Vocabulary Tool separa il vocabolario ontologico dalle entità progettuali. Il registro ontologico acquisisce i termini dichiarati nei grafi OWL; il registro progettuale riguarda le identità introdotte nei documenti. Le due responsabilità sono indipendenti e accedono alla conoscenza tramite un'interfaccia pubblica comune. La specifica disciplina il registro ontologico e il controllo delle categorie dei termini nelle posizioni RDF autorizzate. Non definisce i vincoli strutturali sulle istanze, affidati a SHACL, né un secondo indice dei documenti.

## 2. Estrazione delle dichiarazioni

**VOC-REG-01** — Il registro acquisisce le risorse nominate esplicitamente dichiarate mediante `rdf:type` come `owl:Class`, `rdfs:Class`, `owl:ObjectProperty`, `owl:DatatypeProperty`, `owl:AnnotationProperty`, `rdf:Property`, `owl:NamedIndividual` o `rdfs:Datatype`. Le categorie multiple sono conservate. Un IRI presente soltanto in un riferimento non è una dichiarazione. Gli individui privi di `owl:NamedIndividual` non sono identificati automaticamente da questo profilo. L'identità è l'IRI completo, non il nome locale o il prefisso.

## 3. Disponibilità e attivazione

**VOC-REG-02** — Una sorgente è identificata da modulo esplicito, locatore e grafo RDF. Una sola sorgente per modulo; identità duplicate o sconosciute sono rifiutate. Il registro conserva tutte le sorgenti disponibili. La vista attiva è selezionata esplicitamente e inizialmente vuota. Le dipendenze devono essere incluse dal chiamante: `owl:imports` viene conservato, non risolto né seguito in rete. I prefissi non determinano né proprietà né attivazione. La presenza di un termine in un modulo inattivo è distinta dalla sua assenza dal registro. Una vista attiva non garantisce da sola la chiusura delle dipendenze.

## 4. Informazioni e provenienza

**VOC-REG-03** — Il registro conserva le triple RDF di ciascun modulo, incluse annotazioni, tipi, domini, range, gerarchie e strutture anonime. La vista del grafo attivo conserva soltanto i contributi dei moduli selezionati. Il catalogo riporta le dichiarazioni per sorgente, senza inferenze e senza trasformare le unioni di classi in congiunzioni. Le annotazioni aggiunte da un'altra sorgente sono accessibili nel grafo della vista e nelle triple di quella sorgente. Il catalogo JSON non è una sostituzione del grafo OWL. La provenienza è il locatore della sorgente; non sono inventate posizioni testuali.

## 5. Riproducibilità ed estensione

**VOC-REG-04** — A parità di contenuto RDF, identità dei moduli, locatori e selezione, il report ha ordinamento deterministico. I nodi anonimi sono canonicalizzati per sorgente e separati tra moduli. Non è garantita la persistenza dei loro identificativi tra revisioni del grafo. L'API restituisce grafi indipendenti; le modifiche ai grafi forniti o restituiti non alterano il registro.

**VOC-REG-05** — Una nuova ontologia che utilizza le dichiarazioni supportate entra nel registro senza modifiche Python. Le dichiarazioni dello stesso IRI in sorgenti diverse restano distinte; i conteggi totali riguardano IRI unici. La ricerca per nome locale è un ausilio, non una risoluzione di identità.

## 6. Interfacce

**VOC-REG-06** — API e CLI condividono la stessa estrazione. Il report JSON identifica i moduli attivi e disponibili, le dichiarazioni, i metadati e le triple in sintassi N3. L'estrazione non certifica la validità del progetto o la consistenza OWL. Il controllo di termini sconosciuti, delle categorie d'uso e dei riferimenti a moduli inattivi appartiene al validatore del vocabolario; SHACL conserva la responsabilità sui vincoli strutturali.

## 7. Tracciabilità

| Requisito | Implementazione | Test |
|---|---|---|
| VOC-REG-01 | load_vocabulary | test_extract |
| VOC-REG-02 | select_modules | test_selection, test_invalid_sources |
| VOC-REG-03 | graph, report | test_metadata |
| VOC-REG-04 | _scoped_graph, Registry | test_determinism, test_isolation, test_anonymous_scopes |
| VOC-REG-05 | load_vocabulary, lookup, search | test_extension_and_identity |
| VOC-REG-06 | api, cli | test_cli |

## 8. Validatore del vocabolario

**VOC-VAL-01 — Perimetro esplicito.** `controlledNamespaces` è un elenco non vuoto di prefissi IRI distinti fornito dal chiamante. Il controllo si applica ai predicati e agli IRI in posizione di oggetto di `rdf:type` che iniziano con uno dei prefissi. Non si presume che un IRI di progetto, un individuo nuovo o un termine di un vocabolario esterno sia un errore. Un prefisso Turtle non attiva né autorizza un modulo. In assenza della configurazione il motore non certifica la conformità. Non si controllano gli oggetti ordinari delle proprietà o i datatype dei letterali; i vincoli di tipo, domain e range appartengono a SHACL. Il registro delle entità progettuali resta distinto.

**VOC-VAL-02 — Categoria e disponibilità.** Se il termine è dichiarato in almeno un modulo attivo, è ammesso nella posizione controllata quando almeno una dichiarazione attiva ha categoria compatibile: `class` per l'oggetto di `rdf:type`, una delle categorie property/object-property/datatype-property/annotation-property per il predicato. Se è dichiarato solo in moduli inattivi, produrre `VOC-INACTIVE-TERM`. Se non è dichiarato in alcun modulo disponibile, produrre `VOC-UNKNOWN-TERM`. Se è dichiarato in moduli attivi ma nessuna categoria è compatibile, produrre `VOC-WRONG-CATEGORY`. Non inferire nuove dichiarazioni, non usare nomi locali come identità.

**VOC-VAL-03 — Estensione dichiarativa.** L'aggiunta o l'attivazione esplicita di un modulo modifica il registro utilizzato dal controllo, senza registrazioni Python specifiche per dominio. Il validatore consulta il `Registry` ricevuto e il grafo di progetto asserito; non apre ontologie o file di progetto e non modifica i grafi.

**VOC-VAL-04 — Evidenza e policy.** Ogni situazione identificata contiene la tripla osservata e `focus` sul termine esaminato (`predicate` o `object`). Identità, letterali e blank node vengono conservati attraverso `ddta_diagnostics.rdf.rdf_term` e la validazione DG-EVD. Nessuna coordinata sorgente viene calcolata nel motore. DDTA risolve le occorrenze attraverso il Semantic Source Locator. Il riconoscitore è indipendente dalla severità. L'adattatore usa il Diagnostic Tool con catalogo e policy YAML dedicati. Il profilo predefinito candidato classifica sconosciuto/categoria errata come `error` e inattivo come `warning`; il progettista può fornire una politica alternativa senza modifiche Python. Una classificazione mancante usa il fallback DG-CLS-02 e conserva l'evidenza.

**VOC-VAL-05 — Integrazione.** `VocabularyAdapter` applica il Template Method `DDTAEngine.run`, usa `AnalysisContext` e restituisce `EngineResult v1`. Il manifest registra `vocabulary`; la configurazione di progetto lo abilita esplicitamente. Non è richiesta la copertura globale per il controllo delle posizioni presenti; la copertura nel report resta esplicita. Il payload conserva perimetro, numero di finding e identificativo della policy. Il worker usa lo stesso registro catturato di editing e Contracts; nessun proiettore specialistico viene aggiunto al coordinatore.

**VOC-VAL-06 — Freschezza del catalogo.** Il manifest dichiara `requiresFreshCatalog: true`. Se una modifica inattiva rende il catalogo disponibile obsoleto, la relativa analisi risulta `incomplete` fino al reload. Il coordinatore invalida le diagnostiche precedenti; gli altri motori privi di questo requisito possono continuare a usare la conoscenza attiva valida. Il controllo si svolge prima del worker; la richiesta v2 non viene estesa per questo stato del coordinatore.

| Requisito | Implementazione | Verifica |
|---|---|---|
| VOC-VAL-01/02 | `validation.recognize` | `test_roles_and_scope`, `test_scope_and_exact_evidence` |
| VOC-VAL-03 | `Registry.lookup`, `recognize` | `test_identity_and_categories` |
| VOC-VAL-04 | `rdf_term`, `validate_evidence`, `classify` | `test_scope_and_exact_evidence`, `test_policy_and_isolation` |
| VOC-VAL-05 | `VocabularyAdapter`, manifest e worker | `test_registered_worker_and_location`, `test_policy_and_isolation` |
| VOC-VAL-06 | `EngineManager`, `FrozenResolver`, manifest | `test_dirty_catalog_and_reload` |
