# DDTA — Markdown Service: progetto interno

## Architettura

Stato MD-07G: acquisizione, intervalli, intestazioni, sezioni, fence, liste e SourceMap sono operativi. L'Adapter esegue un solo parsing CommonMark e proietta intestazioni e confini dei contenitori dai token; non conserva token mutabili nel risultato. Le sezioni sono costruite dalla stessa proiezione, senza un secondo parsing.

Per costruire le sezioni, l'Adapter mantiene una pila di indici di intestazioni aperte per ciascun contesto. Una nuova intestazione chiude le sezioni aperte dello stesso contesto aventi livello numerico maggiore o uguale al proprio, applicando il confronto `open.level >= new.level`. Il confine finale predefinito è la fine del contenitore, o del documento per il contesto principale. Il primo figlio determina il termine del contenuto diretto; il padre è identificato da un indice nella collezione ordinata, non da un riferimento ricorsivo. La costruzione è lineare nel numero di intestazioni, al netto del parsing e dell'acquisizione dei contesti. Il modello non conserva pile mutabili.

| Modulo | Responsabilità |
|---|---|
| `__init__.py` | Esportazioni pubbliche |
| `api.py` | Facade; acquisizione file/testo |
| `parser.py` | Adapter CommonMark e costruzione delle collezioni |
| `models.py` | Modello immutabile, interrogazione ed estrazione |
| `source_map.py` | Intervalli e corrispondenze |
| `cli.py`, `__main__.py` | Adattamento terminale |

Solo l'Adapter conosce i token di markdown-it-py. Non ci sono dipendenze da YAML, RDF, motori o LSP. Le API non conservano stato globale applicativo; la gestione delle revisioni è responsabilità del chiamante. Il modello non replica l'albero CommonMark.

## Riutilizzo e migrazione

I componenti integrati con il servizio comune sono `ddta_ontology/source.py`, `ddta_shacl/extractor.py`, `pattern_engine.py` e `ddta_workspace/document_regions.py`. I componenti conservano i controlli specialistici, le posizioni e le aspettative di regressione. Il workspace usa `positions.py` per coordinate LSP UTF-16: non è un sostituto della SourceMap Markdown; rimane esterno. Il renderer verrà affrontato nella riprogettazione prevista, senza anticiparne il refactoring.

La distribuzione comune mantiene il nome `ddta-yaml` (dipendenza dichiarata da Ontology e Diagnostic Tool), ha versione 0.5.0 ed espone i package YAML, Markdown e RDF in `common/pyproject.toml`. La dipendenza markdown-it-py >=4.2,<5 è gestita dal servizio comune. Ontology Tool, SHACL Tool, Pattern Tool e Workspace VS Code utilizzano le API pubbliche di ddta_markdown, conservando le rispettive regole specialistiche di selezione e interpretazione dei contenuti.

## Verifica

I test funzionali utilizzano API pubbliche, input riproducibili e risultati attesi espliciti, con riferimenti alle Verification della specifica. I test unitari possono conoscere le implementazioni interne. Le fixture sono condivise tra verifiche pertinenti. CRLF viene generato da byte espliciti nel test per non dipendere dalla conversione Git. La matrice implementazione/test viene completata insieme alle funzionalità effettivamente realizzate. Le suite preesistenti vengono rieseguite dopo ogni migrazione e i risultati attesi non vengono cambiati per accomodare un refactoring.

## Copertura MD-07B

`test_document_acquisition.py` verifica MD-F01–03, MD-F07, MD-F10:V02, MD-F11 e gli aspetti elementari di MD-LOC-01/06/07. `test_headings.py` verifica MD-F04 limitatamente alle intestazioni, MD-F04:V02 e MD-LOC-02. Le verifiche che includono sezioni, altri elementi o mapping non sono ancora complete.

## Copertura MD-07C

`test_sections.py` aggiunge sette verifiche funzionali per MD-F04, MD-F06, MD-F07, MD-F08, MD-F11 e MD-LOC-03/06/07. Copre le quattro estrazioni, livelli mancanti e titoli duplicati, contesti di citazioni e liste, Setext, esempi in fence, preambolo, intervalli CRLF e Unicode e separazione delle revisioni. Gli undici test MD-07B restano invariati. La copertura degli elementi Markdown diversi dalle intestazioni e sezioni rimane incompleta.

## Copertura MD-07D

L'Adapter intercetta la regola fence nativa attraverso il ruler di markdown-it-py, preservandone gli alias di interruzione. La regola originale decide la sintassi. Prima che il parser ripristini il contesto dei contenitori, l'Adapter confronta il contenuto del token con `StateBlock.getLines` esteso fino all'ultima riga consumata. Se differisce, verifica che l'estrazione senza tale riga coincida con il token; in tal caso la riga è la chiusura. Non si introduce un secondo parser o una scansione regex autonoma dei delimitatori. Il metadato interno viene proiettato nel modello immutabile e non esposto. Questa integrazione dipende dal comportamento del parser 4.x e va qualificata con i test a ogni aggiornamento della dipendenza.

Gli span sono intervalli di righe fisiche, non di singoli caratteri dei delimitatori. I prefissi dei contenitori restano negli estratti originali. La SourceMap di MD-07F tratta separatamente questi prefissi, tabulazioni e normalizzazioni. `top_level` non sostituisce le politiche di ammissibilità dei consumatori, in particolare la colonna zero del workspace.

`test_fenced_blocks.py` aggiunge sette verifiche per MD-F05, MD-F07/08/10/11, MD-LOC-04/06/07/08/09. La copertura della conversione delle posizioni non è ancora completa. I diciotto test precedenti rimangono invariati.

## Copertura MD-07E

L'Adapter proietta `list_item_open` durante la stessa visita dei token. Una pila degli elementi attivi identifica il padre; una pila dei contatori delle liste distingue liste ordinate e non ordinate e conserva la numerazione della sequenza. Il numero scritto e il marcatore provengono dai token nativi, senza una seconda grammatica. Il numero iniziale zero viene preservato. I contesti riutilizzano la pila già utilizzata per intestazioni e fence. Il modello non conserva le pile mutabili.

`find_list_items` combina i filtri con la condizione di inclusione dell'intervallo nell'eventuale sezione; non interpreta il testo delle verifiche. Gli span delle liste restano a livello di righe fisiche; la mappatura dei contenuti normalizzati dei fence è realizzata in MD-07F.

`test_list_items.py` aggiunge sette verifiche funzionali per MD-F12, MD-F07/08/10/11 e MD-LOC-06/07, incluse numerazione, gerarchia, contesti, intervalli CRLF e Unicode, selezione per sezione, esempi in fence e immutabilità. I venticinque test precedenti rimangono invariati.

## Copertura MD-07F

L'Adapter acquisisce, nella regola fence già adattata, l'estrazione nativa per ciascuna riga di contenuto mentre i marcatori del contesto sono ancora disponibili. `StateBlock.getLines` rimane l'unica implementazione dell'estrazione normalizzata. La parte di riga riconducibile alla sorgente è il suffisso comune con la riga nativa, limitata al contesto attivo; gli eventuali spazi iniziali aggiunti dall'espansione parziale di un tab non hanno corrispondenza individuale. L'Adapter verifica che la concatenazione delle righe coincida con il token e che ogni suffisso corrisponda al testo originale dopo le normalizzazioni CommonMark di CRLF, CR e NUL. Una divergenza non riconosciuta viene rifiutata, anziché produrre una mappa arbitraria.

La proiezione costruisce intervalli Unicode originali per i caratteri del contenuto. La struttura interna della mappa è immutabile; attualmente memorizza un intervallo o `None` per carattere, con costo lineare rispetto al contenuto. Le interrogazioni puntuali hanno costo costante; la conversione di intervalli verifica tutti i caratteri selezionati. La struttura interna non è un contratto di rappresentazione serializzata e potrà essere ottimizzata senza modificare le interrogazioni pubbliche. Non viene eseguito un secondo parsing Markdown. L'offset finale segue il confine fisico del contenuto, non una posizione inventata per il delimitatore.

Il `positions.py` del Workspace, verificato sulle sorgenti della baseline DOC02, converte coordinate Python/UTF-16 LSP. Non svolge la funzione di SourceMap e non viene modificato né duplicato in questo incremento. L'adattamento dei parser specialistici e del Workspace rimane MD-08. Nessuna dipendenza da LSP, YAML o RDF viene introdotta.

`test_source_mapping.py` aggiunge sette verifiche funzionali per MD-F09/10/11, MD-LOC-05/06/07/08/09/10: corrispondenze esatte, Unicode e CRLF, indentazione e contenitori, tab sintetici, fine input, CR isolato e NUL, rifiuto fuori dominio e immutabilità. I trentadue test precedenti restano invariati. La verifica aggiuntiva su 5.000 documenti generati è una prova comparativa locale, non una certificazione CommonMark né parte della suite funzionale permanente. La CLI è completata in MD-07G.

## Copertura MD-07G

`cli.py` adatta gli argomenti con argparse, usa esclusivamente le API pubbliche e proietta i risultati in testo. `__main__.py` delega a `main`. Non ci sono ulteriori parser, filtri sintattici o logiche di estrazione. L'output delle estrazioni passa dal flusso binario stdout in UTF-8 per evitare la conversione delle terminazioni su Windows. La CLI richiede una selezione univoca o un indice esplicito; gli errori di acquisizione e selezione non producono contenuto su stdout. Non viene introdotto un contratto JSON: l'API Python rimane il contratto per gli utilizzatori software.

`test_cli.py` aggiunge sette verifiche funzionali MD-F13:V01 mediante subprocess: ispezione, filtri, estrazione dei fence, quattro modalità delle sezioni, selezioni invalide, errori/help e contesto principale. Le verifiche funzionali del servizio sono integrate nella suite generale di regressione del framework.

### Stringa informativa originale e normalizzata

`FencedBlock.raw_info` espone la stringa informativa non troncata del parser; `info` e i filtri esistenti restano invariati. Il consumatore decide quale forma usare per il proprio contratto.
