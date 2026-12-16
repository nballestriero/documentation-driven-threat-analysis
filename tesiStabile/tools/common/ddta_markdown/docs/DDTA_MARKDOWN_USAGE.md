# DDTA — Markdown Service: guida d’uso

## Stato MD-07G

Sono operative `parse_file`, `parse_text`, `MarkdownDocument`, `Heading`, `SourceSpan`, `find_headings`, `Section`, `find_sections`, `extract_section`, `extract`, `FencedBlock`, `find_fenced_blocks`, `ListItem`, `find_list_items` e `SourceMap`. La CLI è operativa. Il nome della distribuzione `ddta-yaml` resta invariato perché già utilizzato dagli strumenti esistenti; il package importabile è `ddta_markdown`.

```powershell
Set-Location "$env:USERPROFILE\Documents\TESI\tesiStabile\tools\common"
python -m pip install -e .
python -B -m unittest discover -s ddta_markdown/tests/functional -v
```

```python
from ddta_markdown import parse_text

document = parse_text("# Titolo\n\n## Intent\n", source_id="buffer:example")
heading = document.find_headings(title="Intent", level=2)[0]
assert document.extract(heading.span) == "## Intent\n"
```

`parse_text(source, *, source_id=None)` non legge file. `parse_file(path)` legge UTF-8 rigoroso senza conversione delle terminazioni e assegna il percorso assoluto come `source_id`. Il titolo è il contenuto inline Markdown, non testo renderizzato. Gli span delle intestazioni comprendono le righe originali, terminazione compresa quando presente. `context` è la tupla degli offset di apertura dei contenitori, vuota per le intestazioni principali. Gli offset sono relativi alla singola revisione, non identificativi persistenti. Gli errori di I/O e decodifica sono propagati.

## Sezioni operative

File UTF-8 e testo in memoria usano lo stesso parser. Le collezioni pubbliche sono immutabili e ordinate per sorgente.

```python
from ddta_markdown import parse_text

document = parse_text("## Intent\n\nDescrizione.\n")
sections = document.find_sections(title="Intent", level=2)
content = document.extract_section(
    sections[0], include_heading=False, include_subsections=True
)
```

`document.sections` conserva una sezione per ogni intestazione riconosciuta. `find_sections(*, title=None, level=None, context=None)` combina filtri esatti; `context=()` seleziona soltanto il livello principale. Il campo `parent_index` è l'indice della sezione padre nella stessa collezione, oppure `None`. Il padre è la più vicina intestazione precedente di livello inferiore numericamente, nello stesso contesto strutturale; non vengono inventati livelli mancanti. Una citazione o un elemento di lista non interrompe la sezione del contesto esterno. Le sezioni annidate nel contenitore terminano al confine del contenitore; non sono figli gerarchici della sezione esterna. Il testo che precede la prima intestazione resta nel sorgente, senza una sezione sintetica.

`section.span` comprende intestazione e contenuto completo; `section.content_span` esclude l'intestazione; `section.direct_content_span` termina prima della prima sottosezione nello stesso contesto. `section.heading.span` identifica l'intestazione. Gli intervalli comprendono le terminazioni originali e gli eventuali spazi, senza trim. Il contenuto diretto può comprendere citazioni e liste con proprie intestazioni, perché non costituiscono sottosezioni dello stesso contesto. `extract_section` ha entrambi i flag impostati a `True` per default e rifiuta una sezione appartenente a un altro snapshot, anche se il testo coincide. Le posizioni e gli indici sono locali alla revisione.

## Blocchi delimitati operativi

```python
from ddta_markdown import parse_text

document = parse_text("~~~yaml ddta-document\nid: MR-002\n~~~\n")
block = document.find_fenced_blocks(info="yaml ddta-document")[0]
assert block.content == "id: MR-002\n"
assert block.closed and block.top_level
assert document.extract(block.content_span) == "id: MR-002\n"
```

`document.fenced_blocks` conserva tutti i fence in ordine sorgente, inclusi quelli incompleti. `find_fenced_blocks(*, info=None, language=None, context=None)` combina filtri esatti e case-sensitive; `raw_info` conserva la stringa informativa del parser prima della rimozione degli spazi esterni; `info` è la stringa informativa del parser senza spazi esterni, `language` la prima parola separata da whitespace (stringa vuota in assenza di info). `context=()` seleziona il livello principale, anche se il fence è indentato; non equivale a una verifica della colonna zero. `delimiter` conserva l'intera sequenza di apertura. `closed` indica la presenza della chiusura effettiva, `top_level` l'assenza di contenitori.

`span`, `opening_span`, `content_span` e `closing_span` delimitano righe fisiche originali complete, terminazioni comprese quando presenti. `closing_span` è `None` se il parser termina il blocco senza delimitatore finale. Gli intervalli originali possono comprendere prefissi di citazione e indentazione; `block.content` è invece il testo interpretato dal parser. Un fence illustrato all'interno di un altro non produce un elemento autonomo. La selezione normativa resta responsabilità degli utilizzatori.

## Liste operative

```python
from ddta_markdown import parse_text

document = parse_text("## Verification\n\n- **V01** — Primo.\n  - Dettaglio.\n- **V02** — Secondo.\n")
section = document.find_sections(title="Verification", level=2)[0]
items = document.find_list_items(section=section, depth=1)
assert len(items) == 2
assert items[0].marker == "-"
assert document.extract(items[0].span).startswith("- **V01**")
```

`document.list_items` conserva gli elementi in ordine sorgente, con il padre prima dei figli. `marker` conserva il marcatore scritto, inclusi eventuali zeri iniziali; `number` è il numero scritto come intero, `ordinal` è il numero nella sequenza visualizzata secondo CommonMark. Entrambi sono `None` per le liste non ordinate. `ordered` distingue i tipi di lista. `depth` conta le liste contenitrici, a partire da uno; `parent_index` identifica l'elemento di lista contenitore, oppure `None`. `context` contiene gli offset dei contenitori fino alla lista corrente, escluso l'offset dell'elemento stesso. Gli indici e i contesti sono locali allo snapshot.

`span` conserva le righe fisiche originali dell'elemento, incluse eventuali righe vuote assegnate dal parser, continuazioni, prefissi, terminazioni e contenuti annidati. Non è un intervallo del solo testo inline. Un elemento illustrato dentro un fence non viene acquisito come lista. Il servizio non interpreta identificativi di verifica o altri significati specialistici.

`find_list_items(*, section=None, include_subsections=True, ordered=None, depth=None, context=None)` combina filtri esatti. Se viene fornita una sezione, seleziona gli elementi interamente contenuti nel suo intervallo di contenuto (diretto oppure completo); non include elementi che attraversano i confini. Rifiuta sezioni appartenenti a un altro snapshot. La selezione per intervallo include anche le liste in citazioni; per limitarsi alle liste direttamente nel contesto della sezione, verificare `item.context[:-1] == section.context`. La profondità è assoluta, non relativa alla sezione. Non viene effettuato un nuovo parsing.

## SourceMap operativa

Ogni `FencedBlock` espone `source_map`, mappa immutabile del contenuto interpretato verso il sorgente originale. Un parser specialistico deve fornire un offset Python Unicode relativo allo stesso `block.content` che ha ricevuto. Nessuna conversione UTF-16 è implicita.

```python
from ddta_markdown import SourceSpan, parse_text

source = "  ```yaml\r\n  name: è😀\r\n  ```\r\n"
document = parse_text(source)
block = document.fenced_blocks[0]
relative = block.content.index("😀")
assert block.source_map.to_source(relative) == source.index("😀")
span = block.source_map.to_source_span(SourceSpan(relative, relative + 1))
assert span is not None
assert document.extract(span) == "😀"
```

`to_source(offset)` accetta interi da zero a `len(block.content)`, inclusa la posizione finale; restituisce un offset sorgente oppure `None` per un carattere sintetico. La posizione finale coincide con `block.content_span.end`, disponibile anche come `end_offset` della mappa. `to_source_span(SourceSpan(start, end))` restituisce un `SourceSpan` originale oppure `None` se l'intervallo include caratteri sintetici. Per un intervallo vuoto usa `to_source(start)`. Gli offset fuori dominio e gli offset non interi sono rifiutati con `ValueError`.

Una LF derivata da CRLF corrisponde a entrambe le unità originali. Se un intervallo attraversa più righe, lo span restituito può contenere indentazione o prefissi di citazione rimossi dal parser tra i caratteri selezionati: non è una ricostruzione del contenuto interpretato. Gli spazi sintetici prodotti dall'espansione parziale di un tab non hanno una posizione individuale esatta e restituiscono `None`. CR isolato e NUL normalizzato hanno invece un carattere originale identificabile. Il servizio non converte coordinate di riga/colonna del parser specialistico o LSP; le conversioni dei rispettivi sistemi di coordinate precedono o seguono questa operazione. La mappa si riferisce esclusivamente alla revisione acquisita.

## CLI operativa

```powershell
python -m ddta_markdown inspect .\FR-018.md
python -m ddta_markdown fences .\FR-018.md --language turtle
python -m ddta_markdown fences .\FR-018.md --language turtle --extract
python -m ddta_markdown section .\FR-018.md --title Verification --level 2 --no-heading
```

`inspect` presenta intestazioni, sezioni, fence, elementi di lista e intervalli originali. `fences` elenca le corrispondenze ordinate, anche incomplete; `--info` e `--language` sono filtri esatti combinabili. `--extract` estrae il contenuto interpretato di una corrispondenza; `--original` (con `--extract`) restituisce invece le righe fisiche originali. `section` estrae la sezione con titolo esatto ed eventuale livello. `--no-heading` e `--no-subsections` escludono rispettivamente intestazione e sottosezioni. Entrambi i comandi di selezione accettano `--top-level` per il contesto principale. Se l'estrazione non ha una sola corrispondenza, occorre indicare `--index` (zero-based nella selezione filtrata); nessuna corrispondenza o indice invalido è un errore. L'elenco vuoto è invece valido.

La CLI non modifica il file. Le estrazioni scrivono esattamente i byte UTF-8 del contenuto selezionato, senza aggiungere newline; il terminale o la redirezione PowerShell possono tuttavia applicare una propria conversione. Le viste di ispezione sono testo per lettura umana, non un formato di scambio strutturato: per elaborazioni software usare l'API Python. Codici di uscita: 0 successo, 1 errore di acquisizione o selezione, 2 argomenti non validi. Gli errori sono inviati a stderr. `--help` documenta le opzioni.
