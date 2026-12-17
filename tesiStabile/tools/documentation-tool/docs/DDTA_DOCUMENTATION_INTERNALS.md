# DDTA — Interni del Documentation Tool

## 1. Responsabilità e dipendenze

La specifica autorevole dei contratti documentali è [DDTA_DOCUMENTATION.md](DDTA_DOCUMENTATION.md). Il Document Schema Loader interpreta il linguaggio dichiarativo v1 e produce contratti effettivi. Non decide la validità dei documenti progettuali; non è un `DDTAEngine`, non registra motori e non ha dipendenze da VS Code, RDF o diagnostiche di progetto.

| Modulo | Responsabilità |
|---|---|
| `ddta_documentation.schema` | Facade di acquisizione, controlli delle dichiarazioni e risoluzione dei contratti. |
| `ddta_documentation.schema_models` | Tipi immutabili, interrogazione di identità e chiavi, errori normativi con provenienza. |
| `ddta_markdown` | Acquisizione del testo, riconoscimento fence e intervalli originali. |
| `ddta_yaml` | Costruzione YAML sicura, rifiuto delle chiavi duplicate e non stringa. |
| `tests/test_schema.py` | Contratto reale, mutazioni negative, equivalenza, provenienza, immutabilità ed estensione sintetica. |

`schema` dipende dai tipi e dai servizi comuni; i tipi non dipendono dal loader. Non si introduce un adattatore quando le API esistenti sono già utilizzabili direttamente.

## 2. Flusso di acquisizione

1. `load_schema_file()` delega a `ddta_markdown.parse_file()` e chiama `load_schema_document()`.
2. `load_schema_document()` individua i fence con info string `yaml ddta-document-schema` e ne verifica la chiusura e il primo livello. `load_yaml()` opera sul contenuto acquisito dal parser, con `key_policy='string'`, `eager=True`.
3. I record comuni e speciali sono controllati; i record di categoria sono raccolti senza presupporre la posizione della scheda comune. Record mancanti o duplicati sono errori.
4. `_read_category()` costruisce i contratti effettivi. Per `parent` elimina il campo vietato o ne esplicita il requisito; nessun consumatore deve ripetere questa operazione.
5. `_check_categories()` controlla riferimenti, duplicati di pattern, collisioni di cartelle e possibilità di una catena gerarchica finita. La raggiungibilità di una radice viene calcolata per punto fisso sulle categorie, senza ricorsione illimitata. Una ricorsione di categoria dotata di un'alternativa verso una radice non è un ciclo tra documenti.
6. Lo snapshot viene restituito soltanto dopo questi controlli. `category_for_id()` e `IdentitySchema.sequence_key()` applicano i pattern agli ID concreti. Le ambiguità osservate durante queste interrogazioni sono errori normativi, non diagnostiche da attribuire ai documenti.

## 3. Tipi, invarianti e localizzazione

`DocumentSchemaSnapshot` conserva la revisione `MarkdownDocument`, il `CommonSchema`, la mappa di `DocumentTypeSchema` e il `ProjectDocumentSchema`. I contratti comprendono `IdentitySchema`, `MetadataField`, `ParentSchema`, `SectionsSchema`, `OntologySchema` ed eventualmente `VerificationSchema`. Le dataclass sono frozen e usano slot; le mappe costruite dal loader sono copie private esposte mediante `MappingProxyType`, le sequenze sono tuple e le espressioni sono oggetti regex compilati. Il modello non conserva contenitori mutabili prodotti dal parser YAML.

`MetadataField.required` vale `None` soltanto per il campo `parent` nel contratto comune. Ogni mappa di categoria è effettiva, con requisiti booleani. `SchemaOrigin` identifica l'intero fence nello snapshot originale; i contratti effettivi mantengono sia la provenienza della scheda sia quella del contratto comune. Per una dichiarazione mancante l'intervallo può coincidere con tutto il documento. `DocumentSchemaError` conserva il percorso logico del campo e le eventuali origini aggiuntive, senza attribuire una posizione inesistente. Il livello di localizzazione puntuale YAML non è ricostruito dal loader.

## 4. Scelte di progettazione

- **Facade:** due ingressi pubblici e un'unica implementazione, così da permettere sia l'utilizzo da file sia il riuso dello snapshot di un editor.
- **Immutable Snapshot:** tutti gli utilizzatori vedono la stessa rappresentazione effettiva; una nuova revisione produce un nuovo risultato.
- **Composizione:** funzioni di lettura dei singoli costrutti e un piccolo lettore di valori con localizzazione comune evitano di duplicare i controlli primitivi. Non c'è una gerarchia di validatori per categoria.

Il loader riconosce le capacità del linguaggio, non le categorie correnti. La sintassi Python delle espressioni regolari è il meccanismo dichiarativo per la corrispondenza degli ID e l'estrazione delle chiavi. Il controllo sintattico dei pattern e delle collisioni identiche avviene in acquisizione; non viene effettuata una dimostrazione universale delle intersezioni o della copertura tra pattern arbitrari. L'interrogazione esplicita impedisce che una sovrapposizione concreta o una mancata estrazione della chiave produca una scelta silenziosa. Questo limite deve essere rispettato dai consumatori: propagare `DocumentSchemaError` come errore della configurazione normativa. La generazione di identificativi e la natura dei documenti non sono ricavate euristicamente dai pattern.

Le scelte di versione, formati e tipi supportati sono dichiarate nella specifica, §13.4. Un nuovo costrutto richiede la revisione del linguaggio e dei suoi test; una categoria conforme non richiede una nuova implementazione.

## 5. Tracciabilità

| Requisito | Implementazione | Prove significative (in `SchemaTests`) |
|---|---|---|
| DS-01 | `load_schema_file`, `load_schema_document` | `test_real_guide`, `test_file_equivalence`, `test_line_endings` |
| DS-02 | `load_schema_document`, YAML Service | `test_bad_yaml`, `test_duplicate_yaml_key`, `test_nonstring_yaml_key`, `test_unclosed_fence`, `test_nested_fence` |
| DS-03 | `_RecordReader`, `_read_common`, `_read_identity`, `_read_sections`, `_read_ontology`, `_read_verification`, `_read_project` | `test_duplicate_category`, `test_duplicate_common`, `test_duplicate_project_document`, `test_missing_common`, `test_invalid_regular_expression`, `test_invalid_sequence_capture`, `test_overlapping_sections`, `test_conflicting_ontology`, `test_invalid_project_cardinality`, `test_empty_identity` |
| DS-04 | `_read_category`, `IdentitySchema`, `VerificationSchema` | `test_order_independent`, `test_effective_fields`, `test_identity_and_sequence`, `test_optional_parent`, `test_verification_and_sections`, `test_project_contract`, `test_conflicting_parent` |
| DS-05 | `_check_categories`, `_read_verification` | `test_parent_rules`, `test_unknown_parent_category`, `test_impossible_required_hierarchy`, `test_recursive_category_with_root_alternative`, `test_unknown_verification_section` |
| DS-06 | `SchemaOrigin`, `DocumentSchemaError`, snapshot Markdown | `test_provenance`, `test_line_endings`, `test_ambiguous_identifier`, `test_sequence_mismatch` |
| DS-07 | `DocumentSchemaSnapshot`, dataclass frozen, mappe proxy | `test_immutable`, `test_effective_fields` |
| DS-08 | `_read_category`, `_check_categories` | `test_extension`, `test_changed_rules_are_authoritative` |
| DS-09 | versione, controlli di forma, risoluzione ID e chiavi | `test_version`, `test_boolean_not_integer`, `test_unknown_nested_key`, `test_unknown_record`, `test_open_metadata_unsupported`, `test_unknown_metadata_type`, `test_invalid_path`, `test_reserved_windows_directory`, `test_invalid_filename_template`, `test_duplicate_identity_pattern`, `test_directory_collision`, `test_ambiguous_identifier`, `test_sequence_mismatch` |
| DS-10 | API Python e dipendenze limitate | Suite standalone con soli Documentation Tool e servizi comuni sul PYTHONPATH. |

Le prove mutano copie in memoria della guida effettiva, evitando una seconda copia normativa da mantenere. La prova di estensione dichiara una categoria sintetica senza cambiare i sorgenti Python. La suite del framework registra questi test permanenti; le prove non costituiscono una qualificazione dell'editor o dei componenti non implementati.

## 6. Acquisizione del singolo documento

I moduli `ddta_documentation.document` e `ddta_documentation.document_models` introducono il primo livello del Document Index. Il loader normativo non cambia; non vengono aggiunti parser Markdown/YAML, dipendenze RDF o accessi all'editor.

| Modulo | Responsabilità |
|---|---|
| `document` | Facade di acquisizione; interpretazione indipendente dei fence; risoluzione delle evidenze di categoria. |
| `document_models` | `DocumentRecord`, `MetadataBlock`, `MetadataProblem` immutabili; accesso a strutture già acquisite. |
| `tests/test_document.py` | Prove di osservazione, errori, snapshot, estensione e separazione delle responsabilità. |

`acquire_document(schema, document, project_path=...)` riceve direttamente i due snapshot (Dependency Injection). `acquire_document_file` delega una sola lettura a `parse_file` e usa la stessa Facade. Il chiamante fornisce il percorso logico relativo alla radice; la corrispondenza tra percorso fisico e logico è responsabilità del futuro livello di progetto. Il record non apre file, non cerca altri documenti e non gestisce cache.

Ogni `MetadataBlock` conserva il fence dello snapshot. I mapping costruiti dal YAML Service con chiavi stringa univoche, in modalità eager, sono distaccati in modo ricorsivo: mappe proxy, tuple per sequenze, frozenset per insiemi, scalari sicuri immutabili. Tipi non ammessi dalla specifica documentale non sono convertiti in stringhe; rimangono evidenze per il validatore. Gli errori di costruzione YAML, incluse alcune eccezioni native prodotte da tag espliciti malformati, restano nel blocco. Un problema di acquisizione di un mapping non costituisce automaticamente una diagnostica; nessuna severità viene stabilita qui. Le coordinate eventualmente presenti nel messaggio YAML sono relative al contenuto del fence, non al documento; il fence originale offre un intervallo reale senza fabbricare coordinate di singola proprietà. Non si introduce un limite autonomo al consumo di risorse del parser YAML.

`DocumentRecord` conserva il documento originale (Immutable Snapshot e composizione), i blocchi di metadati e le osservazioni indipendenti della categoria. `metadata` e `identifier` restituiscono un valore solo in presenza di una singola dichiarazione utilizzabile. `declared_type`, `filename_type` e `directory_type` sono riferimenti ai contratti effettivi già risolti nello schema; non esiste una precedenza implicita. Il flag `project_document_name` non certifica la posizione. `turtle_blocks` e `verification_items` interrogano lo snapshot originale senza un secondo parsing; non interpretano RDF o la grammatica delle Verification. Le relazioni scritte restano accessibili nei metadati; non sono ancora risolte globalmente.

| Requisito | Implementazione | Prove significative |
|---|---|---|
| DI-01 | Facade, Markdown Service | `test_existing_revision`, `test_file_equivalence` |
| DI-02 | Osservazioni indipendenti, Schema Loader | `test_conflicting_evidence`, `test_special_document`, `test_directory_case_evidence`, `test_normative_ambiguity` |
| DI-03 | `_observe_metadata`, YAML Service | `test_bad_yaml`, `test_duplicate_key`, `test_bad_explicit_yaml_tags`, `test_unsafe_tag`, `test_nonmapping_metadata` |
| DI-04 | Snapshot e proprietà di interrogazione | `test_valid`, `test_turtle_evidence`, `test_verification_evidence`, `test_illustrative_outer_fence` |
| DI-05 | Modello senza giudizi di validità | `test_empty_document`, `test_missing_metadata`, `test_missing_section`, `test_invalid_identity`, `test_duplicate_fences`, `test_nested_additional_fence`, `test_unexpected_values_preserved` |
| DI-08 | Percorso logico, identità sorgente e fence | `test_file_equivalence`, `test_bad_logical_path`, `test_bad_yaml` |
| DI-09 | Dataclass frozen e congelamento ricorsivo | `test_immutable_metadata`, `test_file_equivalence` |
| DI-10 | API indipendente e propagazione di errori fisici | `test_file_errors`, suite standalone |
| DI-11 | Contratti effettivi e sezione di verifica dichiarata | `test_extension` |

La distinzione dei candidati, la conservazione di identità duplicate tra file e la costruzione delle relazioni inverse appartengono al livello di progetto (DI-06, DI-07, DI-12), non all'acquisizione singola.

## 7. Costruzione dell'indice di progetto

I moduli `index` e `index_models` compongono i servizi già verificati. La Facade `build_document_index(schema, sources)` riceve snapshot Markdown e percorsi logici. `build_document_index_from_files(schema, project_root, project_paths)` è un ingresso per sorgenti fisiche esplicite: valida l'insieme dei percorsi, risolve la radice e i percorsi, delega a `parse_file` e conserva separatamente gli errori d'acquisizione. Non usa enumerazioni del filesystem e non fa parsing Markdown in proprio. Il controllo della radice non è una protezione contro un filesystem modificato durante la lettura.

La costruzione ordina i percorsi esatti, chiama `acquire_document` una volta per sorgente leggibile e applica il predicato di candidatura alle evidenze del record (nome speciale, categoria di nome/cartella, presenza di fence). Il record non viene interrogato per ricostruire gli ID dal nome del file. Il predicato non è un controllo di conformità e non esclude un candidato perché errato.

`IdentifierOccurrence` collega un ID stringa a un `DocumentRecord` e all'indice del suo `MetadataBlock`. Risolve la categoria e la chiave di progressione attraverso lo schema; gli ID non riconosciuti hanno categoria e chiave assenti. Il flag derivato `effective` significa esclusivamente «una singola dichiarazione di metadati utilizzabile», non «ID valido». Anche le occorrenze non effettive restano indicizzate; il futuro consumatore distingue le evidenze concorrenti.

`DocumentRelation` collega il documento sorgente al fence, alla natura del ruolo scritto (`parent` o `dependsOn`), al target stringa e, per la lista, all'indice originale. Non si risolve il target e non si ricostruiscono coordinate puntuali: `block.fence.span` localizza il blocco nella revisione esatta. La presenza di un ciclo non provoca ricorsione perché si costruiscono soltanto archi diretti. Una sequenza `dependsOn` con valori misti mantiene le posizioni degli elementi stringa; gli altri valori non generano archi inventati.

Durante la costruzione mappe e liste sono locali e mutabili. Alla pubblicazione `DocumentIndex` conserva lo schema e doverosamente copie private delle mappe tramite `MappingProxyType`, con tuple di occorrenze. I record, le occorrenze e gli archi sono frozen dataclass. Le stesse istanze sono riusate nelle mappe dirette e inverse, senza duplicare sorgenti. Gli errori normativi non vengono trasformati in sorgenti illeggibili: interrompono la costruzione, come nel loader.

| Requisito | Implementazione | Prove significative |
|---|---|---|
| DI-01 | Facade, servizio Markdown | `test_no_files_or_second_parse`, `test_snapshot_input_type` |
| DI-05 | Conservazione di candidati ed errori | `test_invalid_fence_candidates`, `test_invalid_string_identity`, `test_file_scope_and_failures` |
| DI-06 | `_identifiers`, `by_identifier`, `by_sequence` | `test_duplicate_identity`, `test_repeated_id_in_same_file`, `test_sequence_key_collision`, `test_bad_sequence_key`, `test_normative_ambiguity_in_competing_fences` |
| DI-07 | `_relations`, `outgoing`, `incoming` | `test_forward_and_reverse_relations`, `test_reference_duplicates_and_self`, `test_cycles_not_expanded`, `test_ambiguous_target`, `test_reference_wrong_types`, `test_no_inferred_transitive_edge` |
| DI-08 | Identità dei record, fence e percorso esplicito | `test_snapshot_and_location`, `test_file_scope_escape`, `test_case_preservation` |
| DI-09 | `_unique_paths`, `_freeze_groups`, frozen dataclass | `test_immutable_index`, `test_order_deterministic`, `test_duplicate_input_path` |
| DI-10 | API indipendente da RDF, editor e diagnostica | Suite standalone |
| DI-11–12 | Schema effettivo e segnali di candidatura | `test_extension`, `test_candidate_signals`, `test_unrelated_turtle`, `test_special_document` |

La lettura fisica è un servizio di convenienza standalone; durante l'editing la gestione del perimetro, delle revisioni e dei buffer rimane responsabilità del Workspace. Le interrogazioni esplicite sono definite nel seguito senza cambiare la distinzione tra evidenza scritta e risoluzione. Non sono ancora realizzati i validatori, i servizi RDF o la selezione transitiva.

## 8. API di interrogazione e risoluzione

Le interrogazioni sono metodi di `DocumentIndex`: applicano filtri su osservazioni esistenti o recuperano direttamente tuple dalle mappe immutabili. Non introducono un secondo indice, una nuova gerarchia di validatori o una cache. `find_documents` usa il percorso esatto e le osservazioni di categoria del `DocumentRecord`; le altre ricerche consultano le mappe di occorrenze. `_filter_relations` applica lo stesso controllo sui ruoli per entrambi i versi. L'opzione `effective_only` vale anche per le occorrenze di ID e progressione, ma non per `resolve_identifier`.

`IdentifierResolution` è una frozen dataclass che conserva il gruppo integrale di occorrenze e la tupla di errori fisici dello snapshot. Lo stato, il flag `is_resolved` e il record restituito sono derivati da queste evidenze senza memorizzare un secondo stato incoerente. Il record è esposto esclusivamente per una singola occorrenza effettiva; anche in presenza di una sorgente non acquisita la risoluzione mantiene il significato locale. `acquisition_complete`, sul risultato e sull'indice, indica che non sono stati comunicati errori fisici nel perimetro acquisito; non costituisce una certificazione del perimetro o dei documenti. Incrociare lo stato della risoluzione e la sufficienza di acquisizione prima di classificare una diagnostica è responsabilità del futuro consumatore.

`build_document_index` accetta facoltativamente `source_failures`, evidenze immutabili fornite dal Workspace o da un altro chiamante che possiede la lettura dei file. Il controllo dei percorsi si applica al perimetro congiunto; si rifiutano duplicati, sovrapposizioni e rappresentazioni di errore non supportate. L'ingresso da file passa ora attraverso la medesima Facade dopo avere acquisito le revisioni e gli eventuali errori. Non vengono lette nuovamente le sorgenti.

| Requisito | Implementazione | Prove significative |
|---|---|---|
| DI-13 | `find_documents`, `find_identifier_occurrences`, `find_sequence_occurrences`, `find_outgoing`, `find_incoming` | `test_filter_category_evidence`, `test_conjunctive_document_filters`, `test_identifier_queries`, `test_sequence_queries`, `test_effective_relation_filter`, `test_query_no_reacquisition_or_normative_rematch`, `test_query_extended_category` |
| DI-14 | `resolve_identifier`, `IdentifierResolution` | `test_resolved`, `test_resolution_not_validation`, `test_missing_not_observed`, `test_ambiguous_distinct_files`, `test_ambiguous_even_with_effective_occurrence`, `test_ambiguous_same_file`, `test_non_effective_single_occurrence`, `test_resolution_immutable` |
| DI-15 | Perimetro unico e `acquisition_complete` | `test_incomplete_file_acquisition`, `test_external_failure_evidence`, `test_failure_only_scope`, `test_duplicate_failure_paths`, `test_invalid_failure_evidence` |

La distribuzione del Documentation Tool passa a 0.2.0 per il Document Index; i produttori e i consumatori usano il contratto operativo corrente. Il formato delle dichiarazioni normative resta invariato. Si mantengono le API dei servizi comuni senza ulteriori adattatori o parsing.
