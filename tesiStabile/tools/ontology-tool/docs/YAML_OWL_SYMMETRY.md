# Caratteristiche OWL dichiarative — simmetria

## Campo `symmetric`

Campo opzionale booleano di una scheda `object-properties` nel formato normativo `yaml ddta-ontology`. Valido per qualsiasi modulo, non soltanto CORE. Non ammesso nelle schede datatype-properties. Il validatore `ddta_ontology/schema.py` verifica tipo e categoria; `ddta_ontology/rdf_builder.py` traduce il valore true in un assioma OWL.

| Valore | Effetto |
|---|---|
| `true` | Emette `rdf:type owl:SymmetricProperty` |
| `false` oppure campo assente | Non emette l’assioma; non dichiara asimmetria |
| Stringa, numero o altro tipo non booleano | Errore di validazione |

Estratto illustrativo di una proprietà (non una scheda normativa completa):

```yaml
iri: ddta:isInverseFunctionOf
domain: ddta:FunctionType
range: ddta:FunctionType
symmetric: true
```

Turtle risultante (estratto):

```turtle
ddta:isInverseFunctionOf a owl:ObjectProperty, owl:SymmetricProperty .
```

Semantica: se `A p B` e `p` è simmetrica, OWL implica `B p A`. Il generatore dichiara l’assioma, non materializza automaticamente le triple inverse. Una query SPARQL su un grafo senza entailment può usare `(p|^p)` per considerare entrambe le direzioni. La simmetria non implica transitività, funzionalità, `owl:inverseOf`, né la riuscita di una trasformazione inversa. I vincoli documentali rimangono separati.

## Verifica

I test in `tests/test_provenance_and_inverse.py` controllano gli assiomi e l’uso della relazione in entrambe le direzioni, anche con un vocabolario indipendente dalla crittografia. La query illustrativa CORE identifica candidati, non certifica il recupero dei dati.

Questa nota è documentazione del tool, non una sorgente di schede normative. Può essere integrata in una futura guida di riferimento completa del formato YAML.
