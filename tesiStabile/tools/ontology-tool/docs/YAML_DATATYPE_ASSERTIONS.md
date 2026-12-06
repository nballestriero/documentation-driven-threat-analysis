# YAML — datatypeAssertions

Campo facoltativo di ogni elemento `individuals` nelle schede `named-individuals` (`yaml ddta-ontology`). La classe e lo stato appartengono alla scheda.

```yaml
record: named-individuals
module: network
status: approved
class: network:Router
individuals:
  - iri: network:R1
    label: {en: Router one, it: Router uno}
    datatypeAssertions:
      - property: network:metric
        value: 1
```

La proprietà deve essere dichiarata come Datatype Property nei moduli selezionati. Il dominio deve essere compatibile con la classe dichiarata (incluse sottoclassi). Se il range indica un unico datatype, `datatype` è facoltativo: il generatore usa la dichiarazione della proprietà, anche se proviene da un altro modulo. Un datatype esplicito deve coincidere con il range concreto dichiarato (o un membro della unionOf); nel caso generale `rdfs:Literal` va specificato il datatype effettivo. Non si introduce ancora una gerarchia di compatibilità tra datatype XSD. Non sono supportate definizioni di datatype personalizzati e letterali con tag di lingua in questo formato.

Il tool riconosce i termini XSD esposti dalla libreria RDFLib, senza una whitelist locale di datatype. Il controllo dei valori usa la proprietà `Literal.ill_typed` della libreria: False consente l'esportazione; True segnala un valore non valido; None segnala un datatype non verificabile dal motore disponibile. Le dichiarazioni di range con termini sconosciuti sono rifiutate. I limiti dei controlli lessicali e delle conversioni RDFLib rimangono applicabili: questo non è un validatore XSD esaustivo. La versione verificata localmente è RDFLib 7.5.0; altre versioni devono superare i test prima dell'utilizzo.

`value` accetta scalari YAML stringa, intero, booleano e float. Sono interpretati come forme lessicali per il datatype dichiarato; i booleani YAML diventano `true`/`false`. Quotare date, orari, stringhe numeriche, decimali per i quali si vuole conservare la precisione lessicale e valori che YAML potrebbe convertire. Un valore già trasformato da YAML (ad es. uno zero iniziale non quotato) non può essere ricostruito. Il letterale viene normalizzato da RDFLib dopo il controllo, in modo coerente con il round-trip del generatore. Si preserva il valore RDF, non necessariamente la forma lessicale originale. Le asserzioni identiche dopo normalizzazione sono rifiutate; più valori distinti sono ammessi salvo vincoli SHACL.

Esempio CORE con range già dichiarati:

```yaml
datatypeAssertions:
  - property: ddta:minOccurs
    value: 0
  - property: ddta:maxOccurs
    value: 1
```

La forma `property/value` facilita l'authoring; `datatype` è disponibile quando serve una scelta esplicita. Un futuro editor può leggere il range e il dominio dal vocabolario selezionato, senza duplicare i datatype nelle schede o codificare conoscenze specifiche dei domini. Il generatore produce RDF standard e non inferisce nuove asserzioni. Nessuna estensione VS Code è installata da questo intervento.
