# Catene di proprietà OWL — `propertyChainAxiom`

Campo opzionale del formato normativo `yaml ddta-ontology`, nelle singole proprietà di un record `object-properties`. Il valore è una lista ordinata di almeno due QName di Object Property dichiarate nei moduli selezionati. Il campo è indipendente dal dominio. L'ordine e le eventuali ripetizioni sono conservati. Sono ammessi riferimenti a proprietà di altri moduli selezionati e al predicato di destinazione stesso.

Estratto illustrativo, non scheda normativa completa:

```yaml
iri: example:relationA
status: approved
domain: example:Entity
range: example:Entity
propertyChainAxiom:
  - example:relationA
  - example:relationB
```

Output RDF/Turtle (estratto):

```turtle
example:relationA owl:propertyChainAxiom (
    example:relationA example:relationB
) .
```

Se `x relationA y` e `y relationB z`, un reasoner appropriato può derivare `x relationA z`. Il generatore dichiara l'assioma e non esegue inferenze. Non materializza proprietà inverse, contratti o garanzie di sicurezza.

## Validazione ed esportazione

- `schema.py` verifica forma, risoluzione e categoria di tutti gli IRI; rifiuta il campo nelle Datatype Property.
- `rdf_builder.py` genera una lista RDF ordinata con blank node deterministici.
- `turtle.py` serializza la lista come collezione Turtle, conservando il comportamento delle unioni OWL già supportate.
- Il workflow esistente verifica l'isomorfismo del grafo dopo il round-trip.

Questa versione supporta una catena per proprietà, composta esclusivamente da proprietà nominate. Non implementa tutte le espressioni OWL 2, né certifica le restrizioni globali del profilo OWL 2 DL (regolarità delle catene, proprietà semplici, ecc.). Le verifiche semantiche ulteriori spettano a un reasoner e al profilo scelto. Eventuali vincoli di progetto, come il divieto di cicli nelle gerarchie, restano di competenza di SHACL.

## Test

`python -m unittest discover -s tests -p test_property_chain.py -v`

Il test di inferenza sul Turtle effettivamente generato richiede `owlrl`. Gli altri test non richiedono un reasoner. I riferimenti inesistenti, le categorie non valide e le liste malformate sono rifiutati.
