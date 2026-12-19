# DDTA — Uso del servizio RDF

Python 3.11 o successivo; installare il package comune `ddta-yaml` 0.5.0
(espone anche `ddta_markdown` e `ddta_rdf`).

```python
from pathlib import Path
from ddta_markdown import parse_text
from ddta_rdf import acquire_source

path = Path("model/FR-01.md").resolve()
text = "```turtle\n<urn:a> <urn:p> <urn:b> .\n```\n"
markdown = parse_text(text, source_id=str(path))
source = acquire_source(path, text, markdown=markdown)
if source.complete:
    graph = source.graph()
    for triple in graph:
        for origin in source.origins(triple):
            print(path, origin.region.start, origin.region.end)
            for occurrence in origin.occurrences:
                if occurrence.triple == triple:
                    print(occurrence.subject)
else:
    print(source.error)
```

Per un file TTL autonomo passare il percorso assoluto con suffisso `.ttl` e il
testo originale; non passare uno snapshot Markdown. Il servizio non legge il
file. Usare il percorso originale, non un file temporaneo, affinché gli IRI
relativi mantengano il significato. Se il chiamante legge un file, deve
conservare i terminatori di riga originali (per esempio con
`path.read_bytes().decode("utf-8")`).

`closed_triples` può essere parziale; `editing_triples` serve esclusivamente
al recupero in modifica. Usare `graph()` per l'intero contributo valido.
Le occorrenze non comprendono necessariamente ogni tripla RDF: consultare
sempre le regioni restituite da `origins()`. I grafi restituiti sono copie
indipendenti. Nessuna posizione viene dedotta dai prefissi o dai nomi locali.

## Interrogare ed esportare un grafo locale

```python
from ddta_rdf import select_triples, serialize_turtle

triples = frozenset(source.graph())
selected = select_triples(
    triples,
    "CONSTRUCT WHERE { ?s <urn:p> ?o }",
)
text = serialize_turtle(selected)
```

`RdfQueryError` segnala query non valide, non supportate o che
produrrebbero nuove asserzioni; `RdfExportError` indica un'esportazione
non equivalente o non riuscita. Il chiamante sceglie se scrivere il
testo e dove. Non usare il profilo locale come endpoint pubblico o
come garanzia di limiti alle risorse. Non viene eseguito alcun rendering.

Per utilizzare i prefissi già acquisiti, senza rileggere il testo sorgente:

```python
bindings = {
    binding
    for triple in selected
    for origin in source.origins(triple)
    for binding in origin.namespace_bindings
}
text = serialize_turtle(selected, namespace_bindings=bindings)
```

Questo esempio presuppone che source sia completa e che selected sia
un suo sottoinsieme. I prefissi sono suggerimenti di resa, non modificano
gli IRI delle triple. La stabilità del testo è riferita al runtime
RDFLib qualificato; non alla riproduzione letterale del sorgente.
