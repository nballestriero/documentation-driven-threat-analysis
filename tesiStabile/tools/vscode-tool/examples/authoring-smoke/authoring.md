# Prova funzionale — Turtle incorporato nel Markdown

Questo documento è una fonte del modello. I due blocchi Turtle sono dichiarazioni effettive, non copie illustrative. Ogni blocco dichiara i propri prefissi. I file `.ttl` del progetto mantengono le altre dichiarazioni.

## 1. Elemento di contratto

Il valore di uscita di `Measure` è descritto inizialmente come pressione, mentre la conoscenza di riferimento richiede una temperatura.

```turtle
@prefix d: <https://w3id.org/ddta/core#> .
@prefix ex: <urn:demo:> .
ex:Result a d:ContractElement ;
    d:hasContentType ex:Pressure ;
    d:minOccurs 1 ;
    d:maxOccurs 1 .
```

**Prova:** sostituire `Pressure` con `Temperature` nel blocco precedente, senza salvare. Attendere la scomparsa della diagnostica `DDTA-RC-NO-SEMANTIC-OVERLAP`. Eseguire, se desiderato, `DDTA: Analyze Entire Project` e verificare il report. Ripristinare `Pressure` per riprodurre la situazione iniziale.

## 2. Dichiarazioni per l'assistenza

La funzione `MarkdownProbe` non è caratterizzata mediante un FunctionType. Serve solo a verificare il completamento ontologico tra file e blocchi.

```turtle
@prefix d: <https://w3id.org/ddta/core#> .
@prefix ex: <urn:demo:> .
ex:MarkdownOutput a d:Contract .
ex:MarkdownProbe a d:Function ;
    d:hasOutputContract ex:Output .
```

**Prova A — Proprietà.** Nel secondo blocco posizionare il cursore subito dopo `d:` nella proprietà `d:hasOutputContract` e premere Ctrl+Spazio. Il risultato atteso è l'insieme delle cinque proprietà contestuali della Function: `hasFunctionType`, `hasInputContract`, `hasOutputContract`, `hasSubFunction`, `mustPrecede`. Non devono comparire `maxOccurs`, `minOccurs`, classi o `true`. Effettuare la stessa prova in `model/functions.ttl`.

**Prova B — Individui.** Nel secondo blocco posizionare il cursore dopo `ex:` in `ex:Output`. Il contratto `Output` proviene da un file TTL diverso. Ripetere in `model/functions.ttl`: deve essere disponibile anche `ex:MarkdownOutput`, dichiarato in questo Markdown. Non sostituire il contratto concreto per questa prova.

**Prova C — Hover.** Portare il mouse su `d:hasOutputContract` nel blocco precedente. Deve apparire la descrizione ontologica DDTA.

**Prova D — Sintassi.** Togliere temporaneamente il punto finale di `ex:MarkdownProbe` nel secondo blocco. La diagnostica sintattica esterna deve riferirsi al Markdown, non a un URI virtuale. Ripristinare il punto senza salvare e attendere la scomparsa della diagnostica.

**Prova E — Testo.** Nel testo descrittivo di questa sezione DDTA non deve proporre classi o proprietà RDF. Il normale editing Markdown rimane disponibile; i suggerimenti di parole e snippet sono disabilitati nella sessione di prova per evitare rumore.

Queste prove sono preliminari al test funzionale completo dei Reference Contracts. I risultati attesi non sono risultati già misurati sul presente editor.

## 3. Localizzazione delle evidenze (prove F–K)

Attendere il completamento delle verifiche automatiche nel canale **DDTA Language Server**. Effettuare le modifiche nel primo blocco Turtle di questo documento, non nei frammenti di istruzioni qui sotto. Non salvare durante le prove. Dopo ogni modifica attendere l'analisi; in Problems (Ctrl+Shift+M) includere anche le informazioni e gli hint. Il messaggio `DDTA-RC-INVALID-STRUCTURE` può avere severità hint in DDTA-DESIGN.

**F — Valore non valido.** Nel primo blocco sostituire `ex:Pressure` con `ex:Temperature` in `hasContentType`, e modificare l'ultima proprietà da `d:maxOccurs 1` a `d:maxOccurs ex:Pressure`. Risultato: l'intervallo della diagnostica `INVALID-STRUCTURE` è esattamente `ex:Pressure` sulla proprietà `maxOccurs`. Il valore non è sintatticamente errato in Turtle: è la cardinalità a non essere valida. La caratterizzazione `Temperature` è necessaria in questa prova affinché il confronto arrivi al controllo dei limiti.

**G — Spazi e a capo.** Aggiungere spazi prima di `d:maxOccurs`, poi spostare l'oggetto sulla riga seguente. La diagnostica deve seguire `ex:Pressure` senza salvare. Aprire il pannello Problems e selezionare la segnalazione se la sottolineatura di un hint non è evidente.

**H — Alias e omonimie.** Aggiungere `@prefix alt: <urn:demo:> .` al primo blocco; cambiare solo l'oggetto di `maxOccurs` in `alt:Pressure`. Il range deve evidenziare `alt:Pressure`. Aggiungere prima di `ex:Result` la dichiarazione `ex:Other a d:ContractElement ; d:hasContentType ex:Pressure .`. L'altro uso non deve ricevere `INVALID-STRUCTURE`.

**I — Due valori in conflitto.** Impostare `d:minOccurs 3` e `d:maxOccurs 1`. Attesi due intervalli, sui valori `3` e `1`, con informazioni correlate. Impostare di nuovo `d:minOccurs 1`: entrambe le segnalazioni devono scomparire.

**J — Riferimento e divergenza.** Impostare `d:maxOccurs 3`. Attesa `DDTA-RC-CARDINALITY` sul valore concreto `3`, con riferimento al limite in `knowledge/measurement.ttl`, ma senza una diagnostica primaria sul riferimento. Ripristinare `d:maxOccurs 1`. Aprire il file di conoscenza e cambiare temporaneamente il suo `maxOccurs 1` in `maxOccurs ex:Pressure`. Atteso `INVALID-STRUCTURE` sul valore errato nel file di conoscenza, non sul progetto. Ripristinare il file di conoscenza.

**K — Sintassi e ripristino.** Impostare nel primo blocco un valore errato, quindi rimuovere l'oggetto e il punto finale di `maxOccurs`: l'analisi è incompleta, la vecchia diagnostica semantica non deve sopravvivere. Ripristinare `d:maxOccurs 1 .`, `d:minOccurs 1` e `d:hasContentType ex:Temperature`: non deve rimanere una diagnostica Contracts per `Measure`. Ripristinare anche gli altri cambiamenti temporanei prima di rieseguire la verifica iniziale (che parte dal valore Pressure).
