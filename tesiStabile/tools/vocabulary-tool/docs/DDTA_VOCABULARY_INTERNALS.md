# DDTA — Funzionamento interno del registro ontologico

## 1. Struttura

`ddta_vocabulary.api` espone `OntologySource`, `Registry`, `Term` e `load_vocabulary`. `ontology/registry.py` contiene l'estrazione e la selezione. `cli.py` adatta i file locali all'API e serializza il report. Non esiste una dipendenza da SHACL, Contracts o VS Code.

## 2. Algoritmo

Il loader ordina le sorgenti per modulo, verifica le identità e canonicalizza ogni grafo mediante RDFLib. Ai blank node viene applicato uno scope deterministico per modulo. Le triple sono conservate in tuple ordinate e mapping non modificabili. L'estrazione visita le dichiarazioni `rdf:type` e raggruppa le categorie per IRI e sorgente. Non applica inferenze RDFS/OWL. `select_modules` condivide i dati immutabili e sostituisce la selezione, senza ripetere l'estrazione. `lookup` e `search` filtrano le dichiarazioni; la ricerca lineare è appropriata per vocabolari di dimensione contenuta. `graph` ricostruisce un grafo indipendente, `report` produce dati serializzabili con termini RDF in N3. La canonicalizzazione può essere costosa su grafi anonimi complessi; non si assume una garanzia prestazionale generale.

## 3. Responsabilità e riuso

Il controllo YAML di `ontology-tool/ddta_ontology/schema.py` verifica le sorgenti prima della compilazione OWL e resta distinto. La selezione e acquisizione del vocabolario sono condivisibili con `EditingService`, che interpreta i vincoli durante l'editing. Il registro non replica l'algoritmo di compatibilità dei tipi, non calcola la chiusura gerarchica e non esegue shape. `ProjectIndex` conserva le dichiarazioni progettuali e i riferimenti; il registro ontologico non ne crea una copia. Il coordinamento delle revisioni e il caricamento automatico delle dipendenze competono al contesto di analisi. Le sostituzioni di implementazioni esistenti richiedono test di equivalenza e integrazione.

## 4. Limiti del profilo

La categoria è ricavata da dichiarazioni esplicite; l'appartenenza a una classe non basta a classificare un IRI come individuo ontologico. L'estrazione conserva più categorie e non decide la loro compatibilità OWL. Non determina la proprietà normativa di un termine in caso di dichiarazioni multiple: conserva tutte le sorgenti. I locatori sono quelli forniti dal chiamante. Il report contiene anche le triple di termini non catalogati, per non perdere informazioni. Le operazioni di selezione non verificano la chiusura delle dipendenze. Gli identificativi anonimi sono deterministici per contenuto invariato.

## 5. Riconoscitore e adattatore

`validation.recognize` visita le triple asserite in ordine deterministico e seleziona le posizioni secondo VOC-VAL-01. Una cache locale per coppia termine/categorie richieste evita lookup ripetuti. `Registry.lookup` distingue disponibilità e attivazione; nessuna chiusura o inferenza viene effettuata. Le evidenze contengono i termini RDF originali attraverso il codec del Diagnostic Tool, usato anche da Contracts e dal trasporto worker. Il motore non importa il localizzatore né il parser documentale. `adapter.VocabularyAdapter` implementa l'hook `analyze` del Template Method; riceve il contesto, valida le opzioni, richiama la API autonoma e classifica ogni finding con il Diagnostic Tool. I file YAML `diagnostic-catalog.yaml` e `diagnostic-policy.yaml` appartengono al componente. Il manifest richiede catalogo fresco; la verifica di questa precondizione e l'invalidazione della revisione spettano all'infrastruttura DDTA. Il modulo non richiede VS Code per essere eseguito. L'adattatore usa solo riferimenti di tipo ad `AnalysisContext`, non importa servizi runtime dell'editor. Il nucleo è verificato da `test_validation.py`; l'integrazione reale è verificata da `test_vocabulary_integration.py` nella suite comune.
