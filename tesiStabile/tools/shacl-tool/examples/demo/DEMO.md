# Ontologia dimostrativa

Fixture autonoma, non normativa per CORE. La misura deve essere un intero. I due controlli sono indipendenti; il secondo verifica un limite attraverso SPARQL solo per mostrare la struttura del risultato.

```turtle ddta-shacl
@prefix demo: <urn:demo:> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

demo:IntegerDatatype a sh:PropertyShape ;
    sh:targetClass demo:Measurement ;
    sh:path demo:amount ;
    sh:datatype xsd:integer ;
    sh:severity sh:Violation ;
    sh:message "La misura deve essere un intero."@it ;
    sh:message "The measurement must be an integer."@en .
```

```turtle ddta-shacl
@prefix demo: <urn:demo:> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

demo:NonNegative a sh:NodeShape ;
    sh:targetClass demo:Measurement ;
    sh:severity sh:Violation ;
    sh:sparql [
        sh:message "La misura non può essere negativa."@it ;
        sh:message "The measurement cannot be negative."@en ;
        sh:select """
            PREFIX demo: <urn:demo:>
            PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
            SELECT $this ?path ?value WHERE {
                $this demo:amount ?value .
                FILTER(datatype(?value) = xsd:integer && ?value < 0)
                BIND(demo:amount AS ?path)
            }
        """
    ] .
```

I blocchi ordinari restano esempi, non regole:

```turtle
@prefix demo: <urn:demo:> .
demo:One a demo:Measurement ; demo:amount 1 .
```
