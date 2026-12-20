# DDTA — Logica e architettura di sviluppo del generatore grafico

## 1. Separazione delle responsabilità

Il motore grafico **interpreta** le regole dichiarate in una o più guide, anche appartenenti a ontologie differenti. Non decide i colori, le forme o le relazioni di un'ontologia in base a nomi presenti nel Python. La struttura RDF è il livello semantico; lo YAML definisce la proiezione e la presentazione; il Mermaid è l'output.

```mermaid
flowchart TB
    subgraph S["Sorgenti autorevoli"]
        G["Guide grafiche CORE / PROCESS / SECURITY / altri moduli"]
        R["Turtle e query"]
        I["Asset SVG"]
    end
    subgraph E["Motore riutilizzabile"]
        A["Estrazione / compilazione"]
        L["Caricamento / selezione"]
        P["Proiezione in IR"]
        M["Rendering Mermaid"]
    end
    G --> A
    I --> A
    R --> L
    A --> P
    L --> P
    P --> M
    M --> O["Output grafici rigenerabili"]
```

Non inserire nel repository del tool copie normative dei Markdown delle ontologie: i sorgenti si trovano in `ontologies/` e sono letti tramite percorsi CLI.

## 2. Generalità e composizione delle ontologie

Il motore è **indipendente dal nome dei moduli**: la libreria non deve contenere nomi codificati di classi CORE o di future classi PROCESS/SECURITY. Il blocco `yaml ddta-visualization` dichiara `module` e `target` (o `subjectClass`), e il catalogo combina regole provenienti da guide diverse. La stessa istanza RDF può essere interessata da relazioni definite in moduli differenti: si conserva il suo IRI, e le occorrenze visuali sono contestuali.

```mermaid
flowchart LR
    CORE["CORE: regole di base"] --> CAT["Catalogo grafico composito"]
    PROC["PROCESS: regole aggiuntive"] --> CAT
    SEC["SECURITY: regole aggiuntive"] --> CAT
    CAT --> RES{"Regole compatibili?"}
    RES -->|sì| VIEW["Proiezione della vista"]
    RES -->|no| ERR["Diagnostica esplicita"]
```

**Comportamento da consolidare prima dell'uso multiontologia stabile:**

1. **Identità e namespace.** Confrontare le regole mediante IRI risolti e riconoscere i conflitti fra prefissi/alias, non basarsi soltanto sulle stringhe QName.
2. **Una sola definizione effettiva per ogni stile.** Ogni classe o proprietà ha una scheda proprietaria; eventuali specializzazioni dichiarano esplicitamente l'ereditarietà grafica. Non modificare silenziosamente lo stile CORE importando PROCESS.
3. **Regole globali.** La versione attuale del catalogo ammette un unico `global-label-style`; quando si leggono più guide deve esistere una politica precisa per il riuso della regola comune, evitando duplicazioni.
4. **Asset SVG.** Due moduli possono avere entrambi `icons/database.svg`: devono essere risolti rispetto alla guida proprietaria senza sovrascriversi per omonimia. Il codice attuale segnala collisioni, ma la convenzione di composizione deve essere verificata.
5. **Relazioni tra ontologie.** Le viste possono mescolare entità CORE, PROCESS e SECURITY, ma archi e contenimenti devono dipendere da regole e dati selezionati, non dal nome del modulo.
6. **Estendibilità.** Nuove classi e relazioni che usano primitive già supportate richiedono YAML e test; nuove primitive di visualizzazione o nuove logiche di vista richiedono un'estensione esplicita del motore.

**Verifica della generalità:** i test coprono il caricamento di più guide con una seconda ontologia illustrativa. Il comportamento con regole globali, namespace o asset conflittuali richiede diagnosi esplicite e non è considerato automaticamente risolto.

## 3. Moduli Python da conservare

| Modulo `src/ddta_viz/` | Responsabilità stabile |
|---|---|
| `extract_guides.py` | Parsing dei blocchi `yaml ddta-visualization` e verifica SVG |
| `catalog.py` | Registro delle regole, ereditarietà grafica, riconoscimento di classi e relazioni |
| `compile_rules.py` | Unificazione e validazione del catalogo grafico, gestione asset |
| `common.py` | Serializzazione YAML/JSON, caricamento RDF, helper IRI |
| `load_graph.py` | Unificazione facoltativa di Turtle |
| `select_graph.py` | Adattatore CLI per query CONSTRUCT locali tramite `ddta_rdf.select_triples` |
| `project_view.py` | Composizione di contenitori, gruppi, individui e archi nell'IR |
| `view_selection.py` | Selezione dichiarativa da snapshot RDF e Registry; non ancora connessa alla CLI completa |
| `graphic_catalog.py` | Catalogo dichiarativo con titolarità e controllo delle sovrapposizioni; collegamento al proiettore da consolidare |
| `model_builder.py` | Costruzione del Graphic Model dall'IR di proiezione CORE |
| `graphic_model.py` | Snapshot grafico immutabile e controllo del contratto |
| `render_mermaid.py` | Backend Mermaid dal Graphic Model; la funzione di ingresso storica delega allo stesso builder/backend |
| `pipeline.py` | Orchestrazione end-to-end e diagnostiche |
| `__init__.py` | Confine del pacchetto Python |

I sette script in `scripts/` sono punti d'ingresso e non duplicano la logica contenuta in `src/`.

## 4. Contratto del modello intermedio (IR)

```mermaid
flowchart LR
    RDF["Individuo RDF\nIRI univoco"] --> DEF["nodes[IRI]\ndefinizione condivisa"]
    DEF --> O1["occurrence A\nID Mermaid A"]
    DEF --> O2["occurrence B\nID Mermaid B"]
    O1 --> H1["Contenitore / ruolo A"]
    O2 --> H2["Contenitore / ruolo B"]
```

L'IR usa `schema: ddta-graph-ir-v2` e distingue:

- `nodes`: **un record per IRI**; identifica il soggetto, il tipo RDF selezionato e gli attributi;
- `occurrences`: uno o più ID grafici per IRI, con percorso di contenimento e ruolo;
- `roots`: albero di oggetti visuali (`individual`, `group`, eventuali layout di realizzazione);
- `edges`: proprietà RDF rappresentabili o proiezioni grafiche esplicitamente dichiarate;
- `diagnostics`: criticità o informazioni sulla vista;
- `statistics`: quantità di triple, individui, occorrenze, radici e archi.

L'ID grafico è costruito in modo deterministico a partire da IRI, percorso e ruolo: **non** deve essere scambiato per un nuovo identificativo RDF.

## 5. Algoritmo di proiezione

```mermaid
flowchart TB
    A["Individui tipizzati e regole di classe"] --> B["Individua relazioni di contenimento"]
    B --> C{"Violazione esplicita?"}
    C -->|"sì"| ERR["Errore di proiezione"]
    C -->|"no"| D["Costruisci radici e gruppi"]
    D --> E["Crea occorrenze per percorso e ruolo"]
    E --> F["Collega archi secondo le regole"]
    F --> G{"IRI ripetuti nella vista?"}
    G -->|"sì"| H["Diagnostica info, identità preservata"]
    G -->|"no"| I["Nessuna informazione di riuso"]
    H --> J["IR + Mermaid"]
    I --> J
```

La verifica `multipleParents: error` dichiarata da una **specifica relazione** resta vincolante; non va confusa con un normale riuso visuale di un contratto consentito dalla vista. I cicli di contenimento restano errori. Per le duplicazioni lecite, `--strict` non deve fallire.

### Contenitori annidati e riuso fra contesti

- **Annidamento:** una sola occorrenza grafica dell'elemento, sotto una gerarchia di contenitori.
- **Riuso di individuo:** almeno due occorrenze con stesso IRI sotto percorsi diversi, oppure sotto lo stesso padre con ruoli diversi.
- **RDF invariato:** nessun individuo nuovo, nessuna tripla aggiunta per soddisfare il disegno.

La rappresentazione di riferimenti ed endpoint di archi in grafi con molte occorrenze richiede controlli aggiuntivi: il renderer attuale sceglie coppie di occorrenze tramite prossimità nell'albero grafico e ordine deterministico. La scelta è riproducibile, ma non necessariamente semanticamente unica in ogni caso.

## 6. Due viste di comunicazione

```mermaid
flowchart LR
    R["Relazioni selezionate"] --> V{"Vista"}
    V -->|association| U["Mostra usesChannel\nsecondo lo YAML"]
    V -->|functional-flow| F["Cerca OUTPUT e INPUT\nper lo stesso contratto"]
    F --> C{"Corrispondenza univoca?"}
    C -->|"sì"| OK["OUTPUT → Channel → INPUT"]
    C -->|"no"| W["Diagnostica: flusso non determinabile"]
```

L'associazione funzionale canale/contratto è una **proiezione dichiarata dallo YAML** e non un evento RDF aggiunto arbitrariamente.

## 7. Principi per modificare o estendere il codice

1. **Nuova classe con primitive già note:** aggiungere una `class-style` nella relativa guida e i test; non inserire nomi della classe nel Python.
2. **Nuova relazione con primitive già note:** aggiungere una `relation-style` o un raggruppamento; verificare il sottografo minimo e il rendering.
3. **Nuova primitiva grafica:** estendere il catalogo e il renderer, aggiungere un caso isolato e una regressione.
4. **Modifica di uno stile:** intervenire nella scheda proprietaria dello stile, poi verificare che l'output cambi senza modifiche al Python.
5. **Nuova vista:** definire il contratto della proiezione (input richiesti, criterio di univocità, archi emessi, diagnostiche), prima di implementarla.
6. **Gestione delle identità condivise:** controllare sempre IRI, percorsi e ruoli; non trasformare una comodità di layout in una restrizione ontologica.

## 8. Test di regressione da mantenere

| Famiglia di test | Aspettativa |
|---|---|
| Parsing e catalogo | YAML validi, riferimenti a SVG risolti, conflitti segnalati |
| Classi e relazioni | Stili e contenimenti determinati dalle regole, senza eccezioni sugli individui |
| Riuso RDF | Un IRI può avere più occorrenze; `--strict` accetta il caso se non ci sono problemi reali |
| Annidamenti e cicli | Annidamenti legittimi rappresentati, cicli rifiutati |
| Comunicazioni | Proiezioni solo con corrispondenze verificabili |
| Determinismo | Stesso Mermaid indipendentemente dall'ordine delle triple |
| Ambiguità | Warning bloccanti con `--strict`, info non bloccanti |
| Regole grafiche | Forma, sfondo, bordo, testo, icone, gruppi e archi confrontati con YAML e aspettative |
| Composizione multiontologia | Guide CORE e almeno un modulo indipendente, conflitti fra regole, namespace, ereditarietà grafica e SVG omonimi |
| Compatibilità futura | Nuova ontologia e nuovo `module` senza modifiche al codice quando usa primitive già esistenti |

La suite non deve dipendere da nomi di release, cartelle di output storiche o hash di una specifica revisione documentale.

## 9. Confini e questioni per la stabilizzazione

Non incorporare direttamente `out/`, release storiche, copie della guida o fixture legate a un singolo progetto applicativo. Gli script di audit esistenti richiedono un controllo delle dipendenze prima di essere inclusi come componenti stabili.

Prima dell'importazione nel repository definitivo occorre riallineare la descrizione della politica `alternate-view` delle guide al comportamento approvato di più occorrenze grafiche per lo stesso IRI. Resta da decidere separatamente se le regole `multipleParents: error` dichiarate da altre relazioni vadano mantenute o riformulate. Non introdurre una decisione normativa soltanto perché il Python è già capace di disegnare qualcosa.

## 10. Collegamento al catalogo grafico modulare (G2B.2B.2A)

- `graphic_catalog.Catalog` è lo snapshot immutabile acquisito dalle guide:
  report, regole, autorità, dipendenze, asset e binding di namespace.
  Il report passa a `ddta-graphic-catalog-v2` perché i binding partecipano
  alla revisione riproducibile; non vengono mantenuti due formati di report.
- `projection_catalog.prepare_rules` usa il risolutore `choose_style`
  già presente. Conserva l'ordine dichiarato delle regole secondo
  dipendenze e provenienza. Il profilo di capacità del proiettore è distinto
  dai filtri semantici dell'utente.
- `catalog.Catalog.from_rules` riutilizza gli indici esistenti senza
  rileggere file YAML o SVG; gli asset vengono presi dalla dichiarazione
  acquisita, non cercati in cartelle di altri moduli.
- `projection_catalog.project_selected` coordina il selettore già
  qualificato, il proiettore e il costruttore del modello. Non incorpora
  un renderer, l'editor, i documenti o una seconda acquisizione RDF.
- I confronti preservano tutte le primitive del modello e i byte Mermaid.
  La provenienza degli asset usa ora i percorsi originali delle guide,
  non i nomi temporanei del compilatore storico.
- Politica interattiva: le anomalie grafiche locali qualificate (stile
  mancante/ambiguo, ruolo composto non applicabile) non bloccano gli
  altri elementi. L'errore strutturale e l'isolamento generale di
  componenti non proiettabili richiedono un incremento ulteriore.
  Non si valida semanticamente il modello e non si reinseriscono elementi
  esclusi. Le diagnostiche rimangono separate dal modello.
- Il caricamento storico del catalogo resta soltanto per CLI e guide non
  ancora migrate: non va introdotto come seconda fonte nel nuovo
  servizio. Si ritirerà quando l'equivalenza dei consumatori sarà dimostrata.

## 11. Contratto pubblico e strategie di rendering (G2B.2B.2B)

Responsabilità e riuso:

- `VisualizationService` (Facade, Dependency Injection): valida la
  richiesta, coordina acquisizione RDF, selezione, proiezione, renderer e
  risultato; non interpreta gerarchie documentali. Non mantiene stato di
  progetto e non apre file delle guide durante il rendering.
- `ddta_rdf.parse_turtle_text`: acquisizione Turtle standalone condivisa;
  nessun recupero parziale per l'editing, nessun accesso a documenti;
  base esplicita o direttiva assoluta nella sorgente. I blank node sono
  canonicalizzati nel nuovo grafo per diagnostiche riproducibili.
- `VisualizationKnowledge` (Immutable Snapshot): Registry, catalogo
  compilato, perimetro di capacità e revisione. L'insieme dei moduli
  visibili appartiene invece alla vista. Il Registry e il servizio
  CONSTRUCT comuni restano le fonti della selezione.
- `graphic_catalog.resolve_variant_choices`: risolve le scelte
  dichiarate per slot e ID; nessun controllo autorizzativo. La variante
  scelta vale anche per l'individuazione delle relazioni inline,
  non soltanto per i colori; non può ritoccare il catalogo originale.
- `RendererBackend` (Strategy): formato, media type, revisione,
  validazione delle opzioni, serializzazione da Graphic Model e
  presentazione dichiarata. `MermaidBackend` riusa
  `MermaidPresentation` e `render_model`. Non riceve RDF o documenti.
  Il test con un backend testuale fittizio verifica il contratto,
  non una implementazione SVG.
- `presets`: acquisizione esplicita di YAML tramite il loader comune,
  validazione su schema, copia di configurazione. Il servizio non
  conosce gli ID dei preset.
- `result`, `revisions` e `visualization_diagnostics`: envelope
  validato, hash, statistiche, diagnostiche e riferimenti RDF verificati.
  Non è un motore di validazione ontologica.

Gli schemi view e request sono v2; il result è v3 e il Graphic Model
è v2. Produttori, consumatori di prova e test sono aggiornati insieme. Una sola versione per
contratto; render/preset sono schemi condivisi v1. Le capacità e le
opzioni di un backend sono validate a runtime, non tramite una lista
di nomi di renderer codificata nello schema. Si accetta un solo
artefatto testuale per richiesta riuscita; le estensioni binarie o
multi-artefatto richiederanno una revisione esplicita del contratto.

Le revisioni distinguono contenuto e base della sorgente, token del
client, vista risolta, conoscenza acquisita, formato/versione del
renderer e opzioni/presentazione. Non sono timestamp o ID della
richiesta. La revisione del modello resta quella del Graphic Model.

La selezione parziale non inventa triple o stili. Gli errori globali
non producono un diagramma, e la politica di reporting non elimina i
vincoli esplicitamente bloccanti delle primitive ancora storiche.
La GUI gestirà transizioni, richieste obsolete, debounce, cache e
persistenza senza modificare il contratto semantico. Le guide e i CLI storici restano per ora protetti dalle regressioni.

## 12. Proiezione delle primitive composte (G3)

- `primitive_features`: selettori espliciti, composizione di ruoli binari
  e riuso del gruppo di contratti già dichiarato. L'indice operativo è una
  copia per proiezione; nessuna modifica al catalogo acquisito.
- `Catalog`: ereditarietà grafica esplicita e asset della regola di
  origine. La gerarchia Registry risolve tra tipi esplicitamente
  asseriti e verifica l'applicabilità dei ruoli; non aggiunge classi RDF
  e non usa automaticamente stili di superclassi non dichiarati.
- `CompoundLayout`: riordina occorrenze già selezionate usando relazioni
  e campi delle dichiarazioni composte. Una condizione condivisa può
  avere più occorrenze con lo stesso IRI. Il join di rami sovrapposti
  resta esterno al gruppo; non si genera un arco RDF.
- `context_layout`: costruisce occorrenze contestuali secondo
  `objectPresentation`; conserva le occorrenze con altri ruoli.
- `layout_plan`, `model_builder`, `appearance`: assegnano scope,
  endpoint, marker, attributi grafici e riferimenti a una struttura
  indipendente da Mermaid. `render_mermaid` serializza soltanto le
  primitive del modello v2, incluso diamond/circle/displayText.
- `projection_catalog`: riusa il selettore comune; controlla la perdita
  di membri dichiarati di una composizione concorrente senza
  reintrodurre elementi esclusi. Le anomalie rappresentative sono
  separate dai motori di validazione.

Non sono introdotti renderer specifici per PROCESS o DATA nel nuovo
servizio. Il vecchio percorso rimane soltanto per consumatori non
migrati e per la verifica di conservazione. Il perimetro di capacità,
le scelte di stile, la selezione semantica e la serializzazione restano
separati. Le regole grafiche effettivamente supportate oggi non
equivalgono a un linguaggio arbitrario di layout. Una nuova primitiva
richiede specifica, implementazione generale e test.
