# DDTA — Convenzioni editoriali delle guide ontologiche

Le guide ontologiche costituiscono la sorgente completa della documentazione del linguaggio e sono predisposte per l’inclusione nella tesi. Il Markdown è il documento sorgente; gli artefatti formali e le eventuali rappresentazioni editoriali sono prodotti a partire da esso, non mantenuti come definizioni indipendenti.

## Indice

- [Organizzazione comune](#organizzazione-comune)
- [Schede ontologiche](#schede-ontologiche)
- [Figure ed esempi](#figure-ed-esempi)
- [Dichiarazioni formali](#dichiarazioni-formali)
- [Integrazione nella tesi](#integrazione-nella-tesi)

## Organizzazione comune

Ogni guida di modulo adotta cinque parti, con un indice navigabile iniziale e collegamenti interni stabili:

| Parte | Responsabilità |
|---|---|
| I — Fondamenti e obiettivi | Ruolo del modulo, principi e dipendenze semantiche. |
| II — Definizione del vocabolario | Classi, proprietà e vincoli strutturali. |
| III — Caratterizzazione semantica ed estendibilità | Caratterizzazioni, specializzazioni e integrazione con altri moduli. |
| IV — Esempi integrativi | Applicazioni combinate, limiti interpretativi ed esempi di estensione. |
| V — Generazione ed interoperabilità | Estrazione, validazione, riproducibilità ed esportazione. |

Le sezioni possono variare per contenuto e numero. CORE, PROCESS e DATA sono moduli distinti del nucleo fondante; l’ordine didattico non costituisce una nuova dipendenza ontologica.

## Schede ontologiche

La struttura comune delle schede, adottata nel CORE, comprende: identificazione, definizione e motivazione; relazioni e semantica; interrogazioni SPARQL pertinenti; vincoli di completezza e coerenza con Shape SHACL nativi; esempi illustrativi. Le dichiarazioni normative sono collocate accanto alla definizione cui appartengono. Le sottosezioni non pertinenti possono essere omesse. Le cardinalità documentali sono distinte dagli assiomi OWL e dai controlli implementati.

## Figure ed esempi

Gli esempi formalizzati come grafi RDF utilizzano Turtle autonomo e, quando rappresentati graficamente, Mermaid prodotto dal Visualization Tool secondo la guida grafica del modulo. Il diagramma generato non viene corretto manualmente. Le figure concettuali, architetturali o metodologiche possono utilizzare SVG statici in una cartella `figures/`, con riferimenti relativi, didascalia, attribuzione della fonte e indicazione esplicita della natura illustrativa. L’assistenza AI nella realizzazione grafica va dichiarata secondo le regole editoriali applicabili. Non si introduce semantica RDF mediante una figura.

## Dichiarazioni formali

Il vocabolario OWL/RDF è dichiarato in blocchi `yaml ddta-ontology`; gli Shape normativi sono scritti in blocchi `turtle ddta-shacl`. Le query sono espresse in SPARQL nativo. Le convenzioni grafiche sono definite mediante le dichiarazioni della guida grafica. Le dichiarazioni normative sono esportate separatamente dagli esempi. Per ciascun controllo documentale devono essere definiti severità, grafi utilizzati e fase di validazione, inclusa la politica di inferenza. Le proposte non approvate e i registri di sviluppo rimangono fuori dalla specifica normativa; i limiti semantici del modello sono documentati.

## Integrazione nella tesi

I documenti CORE, PROCESS e DATA sono predisposti come capitoli autonomi della definizione del linguaggio. L’indice locale resta utile nell’authoring; i riferimenti stabili e le didascalie consentono di ricomporre i capitoli e numerare sezioni, figure e tabelle nel documento complessivo. La conversione editoriale deve conservare il contenuto integrale, risolvere i riferimenti relativi, includere i grafici vettoriali e preservare i blocchi di codice e la distinzione tra esempi e dichiarazioni. Il formato finale dipende dal modello editoriale adottato per la tesi.
