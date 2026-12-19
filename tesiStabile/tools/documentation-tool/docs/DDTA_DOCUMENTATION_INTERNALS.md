# DDTA — Interni del Documentation Tool

## 1. Responsabilità e dipendenze

La specifica autorevole dei contratti documentali è [DDTA_DOCUMENTATION.md](DDTA_DOCUMENTATION.md). Il Document Schema Loader interpreta il linguaggio dichiarativo v3 e produce contratti effettivi. Non decide la validità dei documenti progettuali; non è un `DDTAEngine`, non registra motori e non ha dipendenze da VS Code, RDF o diagnostiche di progetto.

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

Il loader riconosce le capacità del linguaggio, non le categorie correnti. La sintassi Python delle espressioni regolari è il meccanismo dichiarativo per la corrispondenza degli ID e l'estrazione delle chiavi. Il controllo sintattico dei pattern e delle collisioni identiche avviene in acquisizione; non viene effettuata una dimostrazione universale delle intersezioni o della copertura tra pattern arbitrari. L'interrogazione esplicita impedisce che una sovrapposizione concreta o una mancata estrazione della chiave produca una scelta silenziosa. Questo limite deve essere rispettato dai consumatori: propagare `DocumentSchemaError` come errore della configurazione normativa. La generazione di identificativi non è ricavata euristicamente dai pattern. La natura locale può essere estratta soltanto da un gruppo nominato e da una mappatura dichiarata esplicitamente, oppure da un valore fisso.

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

La lettura fisica è un servizio di convenienza standalone; durante l'editing la gestione del perimetro, delle revisioni e dei buffer rimane responsabilità del Workspace. Le interrogazioni esplicite sono definite nel seguito senza cambiare la distinzione tra evidenza scritta e risoluzione. Lo Structure Validator usa l'indice senza modificarlo; il Relations Validator, i servizi RDF e la selezione transitiva sono responsabilità separate.

## 8. API di interrogazione e risoluzione

Le interrogazioni sono metodi di `DocumentIndex`: applicano filtri su osservazioni esistenti o recuperano direttamente tuple dalle mappe immutabili. Non introducono un secondo indice, una nuova gerarchia di validatori o una cache. `find_documents` usa il percorso esatto e le osservazioni di categoria del `DocumentRecord`; le altre ricerche consultano le mappe di occorrenze. `_filter_relations` applica lo stesso controllo sui ruoli per entrambi i versi. L'opzione `effective_only` vale anche per le occorrenze di ID e progressione, ma non per `resolve_identifier`.

`IdentifierResolution` è una frozen dataclass che conserva il gruppo integrale di occorrenze e la tupla di errori fisici dello snapshot. Lo stato, il flag `is_resolved` e il record restituito sono derivati da queste evidenze senza memorizzare un secondo stato incoerente. Il record è esposto esclusivamente per una singola occorrenza effettiva; anche in presenza di una sorgente non acquisita la risoluzione mantiene il significato locale. `acquisition_complete`, sul risultato e sull'indice, indica che non sono stati comunicati errori fisici nel perimetro acquisito; non costituisce una certificazione del perimetro o dei documenti. Incrociare lo stato della risoluzione e la sufficienza di acquisizione prima di classificare una diagnostica è responsabilità del futuro consumatore.

`build_document_index` accetta facoltativamente `source_failures`, evidenze immutabili fornite dal Workspace o da un altro chiamante che possiede la lettura dei file. Il controllo dei percorsi si applica al perimetro congiunto; si rifiutano duplicati, sovrapposizioni e rappresentazioni di errore non supportate. L'ingresso da file passa ora attraverso la medesima Facade dopo avere acquisito le revisioni e gli eventuali errori. Non vengono lette nuovamente le sorgenti.

| Requisito | Implementazione | Prove significative |
|---|---|---|
| DI-13 | `find_documents`, `find_identifier_occurrences`, `find_sequence_occurrences`, `find_outgoing`, `find_incoming` | `test_filter_category_evidence`, `test_conjunctive_document_filters`, `test_identifier_queries`, `test_sequence_queries`, `test_effective_relation_filter`, `test_query_no_reacquisition_or_normative_rematch`, `test_query_extended_category` |
| DI-14 | `resolve_identifier`, `IdentifierResolution` | `test_resolved`, `test_resolution_not_validation`, `test_missing_not_observed`, `test_ambiguous_distinct_files`, `test_ambiguous_even_with_effective_occurrence`, `test_ambiguous_same_file`, `test_non_effective_single_occurrence`, `test_resolution_immutable` |
| DI-15 | Perimetro unico e `acquisition_complete` | `test_incomplete_file_acquisition`, `test_external_failure_evidence`, `test_failure_only_scope`, `test_duplicate_failure_paths`, `test_invalid_failure_evidence` |

La distribuzione 0.8.0 del Documentation Tool comprende il Document Index, lo Structure Validator, il Relations Validator e le API di navigazione, prospettiva, suggerimento degli identificativi e generazione Markdown. Produttori e consumatori usano il linguaggio normativo corrente (v3). Si mantengono le API dei servizi comuni senza ulteriori adattatori o parsing.

## 9. Structure Validator — profilo locale

La Facade `validate_document_structure` in `structure.py` riceve `DocumentIndex` (Dependency Injection) e usa lo schema e il record della stessa revisione. I controlli sono funzioni distinte per gruppi di responsabilità, senza motore generico di regole, registro parallelo o condizioni per singola categoria. `_metadata_check` usa le evidenze `MetadataBlock` originali; `_fields_check` usa i campi effettivi o esclusivamente il contratto comune se la categoria non è risolta; `metadata_rules.metadata_violations` e la funzione interna `_field_violations` gestiscono i tre tipi di campo supportati dalla versione 3; `_identity_check` confronta l'identità dichiarata e il percorso esatto; `_project_document_checks` usa il contratto speciale distinto. Le regole di esistenza, compatibilità e ciclicità dei target non sono ricostruite.

Il modulo `structure_models` definisce dataclass frozen per evidenza, finding, esito di controllo e risultato. I gruppi di evidenze, origini, finding ed esiti sono tuple. Lo stato è derivato: prima le violazioni osservate, poi l'incompletezza, altrimenti conformità; l'indicatore separato `complete` non perde l'informazione sull'insufficienza di evidenze. Il profilo esplicito limita il significato della verifica. Il record e le occorrenze dell'indice non vengono riscritti. Non sono previste letture di file, parser aggiuntivi, cache, modifica della guida o generazione di ID. Il controllo dei riferimenti usa il resolver normativo dei pattern, non le mappe di destinazione del progetto.

La localizzazione riusa `SourceSpan` e `SchemaOrigin`; un finding può collegare più fence. I campi YAML si localizzano al fence, non a coordinate di chiave ipotizzate. La classificazione è effettuata dall'adattatore separato descritto nella sezione 9.3. Nessun livello di severità è cablato.

| Requisito | Realizzazione e prove permanenti in test_structure.py |
|---|---|
| DV-S01 | Facade; test_valid_local_profile, test_no_reacquisition, test_no_global_uniqueness, test_unknown_and_excluded_path |
| DV-S02 | _metadata_check; test_missing_metadata, test_duplicate_metadata, test_nested_metadata, test_unclosed_metadata, test_malformed_yaml, test_duplicate_yaml_key, test_nonmapping_metadata, test_metadata_position, test_leading_whitespace, test_example_does_not_count |
| DV-S03 | _fields_check, metadata_rules.metadata_violations, _field_violations; test_missing_mandatory_fields, test_forbidden_parent, test_unknown_field, test_wrong_scalar_types, test_invalid_status, test_blank_title, test_reference_format, test_scalar_reference_list, test_mixed_reference_list, test_empty_optional_list, test_ambiguous_reference_is_normative_error |
| DV-S04 | _identity_check, _project_document_checks; test_empty_id, test_wrong_id_type, test_wrong_filename, test_wrong_directory, test_nested_directory, test_case_mismatch, test_project_document_local, test_project_document_forbidden_metadata, test_project_document_placement |
| DV-S11 | Immutable Snapshot, SourceSpan; test_original_evidence_crlf, test_empty_document, test_unclassified_and_immutable, test_deterministic |
| DV-S12 | Esiti e incompletezza indipendenti; test_unresolved_id_common_fields, test_missing_metadata, test_unreadable_source, test_peer_failure_does_not_invalidate_local_check |
| DV-S13 | Contratti effettivi e comuni; test_new_category, test_changed_common_policy, test_new_common_field, test_configured_project_document_name |
| DV-S14 | Indipendenza; test_relations_not_validated, test_no_reacquisition |

### 9.1 Controlli del contenuto

La Facade compone i controlli di metadati/identità con `_content_checks` in `structure_content.py`. Le funzioni `_title_check`, `_sections_check`, `_turtle_check` e `_verification_check` operano sulla stessa revisione e sullo stesso contratto. Non esiste un'altra API pubblica o un secondo profilo di metadati. I factory di evidenza/finding sono condivisi internamente in `structure_models.py`.

Il Markdown Service decide l'esistenza, il tipo, la struttura, il contesto, la chiusura e gli intervalli di heading, section, fence e list item. Soltanto `_condition_prefix` interpreta la piccola grammatica specialistica di prefisso della condizione su una voce già acquisita (non analizza Markdown libero). Il pattern, sezione, minimo e unicità provengono da VerificationSchema. Non sono presenti condizioni per MR, DEC, FR o SR. Il controllo Turtle è strutturale: riusa i fatti di forma di `ddta_rdf.inspect_fence`, applicando il contratto documentale senza chiamare il parser RDFLib.

Risultato e schema mantengono le loro proprietà immutabili. La Facade non esegue I/O. Un fence radice incompleto è trattato come evidenza di possibile contenuto non osservabile; le osservazioni positive rimangono disponibili. Non si inferiscono assenze dalla parte potenzialmente nascosta.

| Requisito | Realizzazione e prove permanenti in test_structure_content.py |
|---|---|
| DV-S06 | _title_check; test_missing_title, test_duplicate_title, test_title_mismatch_provenance, test_title_position, test_setext_title, test_title_exact_written |
| DV-S07 | _sections_check; test_required_section_missing, test_duplicate_section, test_exact_section_names, test_nested_headings, test_optional_and_subsections |
| DV-S08 | _turtle_check; test_turtle_not_parsed, test_turtle_extra_info, test_nested_turtle, test_indented_turtle, test_unclosed_turtle, test_required_turtle, test_project_turtle_forbidden |
| DV-S09 | _verification_check, _condition_prefix; test_verification_formats, test_verification_duplicate, test_verification_invalid_id, test_verification_empty_text, test_verification_nested_not_counted, test_verification_not_plain_prose, test_verification_nonconsecutive |
| DV-S11–12 | test_crlf_unicode_evidence, test_unresolved_category, test_missing_verification_section, test_duplicate_verification_section, test_unclosed_root_does_not_invent_missing, test_unclosed_root_inside_verification, test_existing_violation_with_unclosed_root |
| DV-S13 | test_new_category_content, test_changed_sections, test_additional_sections, test_required_turtle, test_changed_verification_minimum, test_changed_verification_pattern, test_changed_verification_section, test_changed_verification_uniqueness |
| DV-S14 | test_turtle_not_parsed, test_literal_example, prove di non riacquisizione e indipendenza in test_structure.py |

### 9.2 Controlli globali e composizione dei risultati

`structure_project.py` espone `validate_project_structure(index, *, scope)`: una Facade distinta per il perimetro di progetto che compone la Facade locale senza chiamare di nuovo l'acquisizione. `_uniqueness_check` usa le mappe `by_identifier` e `by_sequence` senza ricostruire gruppi di parsing o reimplementare i pattern. La selezione delle occorrenze ordinarie valide mantiene anche quelle non effettive, quando mostrano una ripetizione tra percorsi distinti. Si distingue la collisione di identità dalla collisione di chiave fra ID differenti. Le evidenze riportano i fence originali e le origini delle schede; l'ordine è quello deterministico dell'indice.

`_framing_check` riusa `find_documents(project_document_name=True)` e le osservazioni dei percorsi falliti. Il confronto esatto con il nome della radice e il limite superiore dichiarato hanno significati distinti. Il flag di presenza del nome non certifica la collocazione. Le regole locali non si ripetono. `ProjectStructureResult` è uno snapshot frozen con i risultati locali, due esiti globali e gli errori di sorgente. Il perimetro è un argomento obbligatorio della Facade; non viene ricavato da `acquisition_complete`. Le property derivano completezza e stato senza introdurre un secondo stato mutabile.

| Requisito | Realizzazione e prove permanenti in test_structure_project.py |
|---|---|
| DV-S05 | _uniqueness_check; test_duplicate_identity_cross_document, test_duplicate_same_file_only_local, test_disputed_declaration_cross_document, test_invalid_ids_not_global, test_sequence_conflict, test_no_sequence_duplicate_for_same_id, test_both_conflict_types, test_sequence_category_isolation |
| DV-S10 | _framing_check e controlli locali; test_empty_complete_project, test_framing_duplicate, test_framing_wrong_case, test_framing_wrong_path, test_framing_metadata_and_turtle_local |
| DV-S11 | test_duplicate_identity_cross_document, test_determinism, test_immutable_result |
| DV-S12 | test_scope_is_required, test_partial_without_framing, test_partial_with_framing, test_duplicate_observation_preserved_partial, test_unresolved_metadata, test_root_source_failure, test_different_source_failure, test_failed_special_name_peer, test_duplicate_with_failed_source |
| DV-S13 | test_new_category_sequence_contract, test_framing_declared_name_and_optional_min |
| DV-S01/DV-S14 | test_local_outcomes_match, test_no_io_or_reacquisition, test_relations_not_checked |

### 9.3 Adattamento al Diagnostic Service

`structure_diagnostics.py` realizza un Adapter: converte `StructureFinding` in nuovi dizionari del tipo `Finding` e chiama esclusivamente `ddta_diagnostics.classify`. `evidence` è una lista di record con `projectPath`, `sourceId`, `span` (start/end semiaperti o null); `normativeOrigins` contiene sourceId e span. Si conservano code, ruleId, message e field. Le istanze originali non sono mutate, e ogni conversione produce nuovi contenitori anche per gli intervalli. La severità e l'eventuale errore di configurazione provengono dal classificatore, non dal validatore. Il contratto software della policy è quello del Diagnostic Service; la dipendenza Python dichiarata è `ddta-diagnostics>=0.1,<1`.

`diagnostics/catalog.yaml` contiene l'inventario dei codici riconosciuti, non regole di struttura. `diagnostics/default-policy.yaml` è una politica esplicitamente selezionabile, non un fallback implicito. Una nuova categoria con costrutti supportati riutilizza le stesse classi di violazione. Il catalogo è verificato attraverso fixture reali che esercitano tutti i codici emessi, non tramite una seconda implementazione delle regole.

| Requisito | Prove permanenti in test_structure_diagnostics.py |
|---|---|
| DV-S11 / DG-CFG-01–03 | test_default_policy_complete, test_catalog_matches_observed_codes, test_unknown_policy_code_rejected |
| DV-S11 / DG-CLS-01 | test_select_different_policy, test_classification_uses_common_service, test_classification_json_ready |
| DV-S11 / DG-CLS-02–03 | test_missing_classification, test_reclassify_fresh_records, test_detached_output, test_path_only_evidence, test_output_order |
| DV-S12 | test_no_diagnostic_for_incomplete_check |

L'integrazione con il registro dei motori del Language Server, il trasporto LSP e il collaudo GUI sono fasi distinte. Il Relations Validator non appartiene a questo componente strutturale.

## 10. Relations Validator

### 10.1 Risoluzione di riferimenti

`relations.py` espone `resolve_document_references(index, *, scope)` (Facade, Dependency Injection). Consuma `index.relations` senza esaminare nuovamente YAML o Markdown, e utilizza il resolver di categoria dello snapshot soltanto per determinare l'applicabilità del formato. Non produce una seconda diagnostica di formato. Le regole di ammissibilità dei campi si leggono dal contratto effettivo già risolto dell'indice. Il flag di documento speciale è quello acquisito da Document Index.

`_resolve_reference` combina l'ammissibilità dell'occorrenza con `DocumentIndex.resolve_identifier`. Quando fra le occorrenze del target figurano dichiarazioni in Project Framing, prepara una proiezione dell'esistente `IdentifierResolution` mediante `dataclasses.replace`; tutte le occorrenze ordinarie rimangono le stesse istanze. Le occorrenze escluse sono conservate nel risultato. Le proprietà dell'esistente `IdentifierResolution` definiscono ambiguità, non effettività e disponibilità del target senza una seconda implementazione del resolver. La distinzione tra assenza accertata e non osservazione dipende dalla copertura dichiarata e dalla presenza di identità irrisolte o sorgenti fallite.

`relation_models.py` contiene frozen dataclass `ReferenceResolution` e `ReferenceResolutionResult`, con tuple e riferimenti all'indice immutabile. Non memorizzano uno stato di validità globale del progetto. Ogni riferimento conserva l'oggetto `DocumentRelation` originale; l'evidenza è accessibile attraverso il suo `block` e le occorrenze del target. La property di copertura è calcolata dalle evidenze conservate. Non si costruisce un secondo modello per localizzare posizioni o per interpretare le relazioni. I due validatori possono riutilizzare i fatti dell'indice senza dipendenze reciproche.

| Requisito | Realizzazione e prove permanenti in test_reference_resolution.py |
|---|---|
| DV-R01 | Facade; test_exact_index_objects_reused, test_no_io_structure_or_reacquisition, test_excluded_prose_not_candidate |
| DV-R02 | _resolve_reference; test_source_non_effective, test_unresolved_source_category, test_source_forbidden_parent, test_invalid_written_target, test_project_framing_source_excluded, test_mixed_list_valid_entries |
| DV-R03 | IdentifierResolution; test_resolved_parent, test_resolved_dependency, test_missing_target_complete, test_target_ambiguous, test_ambiguous_same_record, test_target_non_effective, test_project_framing_only_target_excluded, test_project_framing_does_not_shadow_valid_target, test_no_guess_based_on_target_path |
| DV-R07 | ReferenceResolution e ReferenceResolutionResult; test_original_evidence, test_exact_index_objects_reused, test_repeated_references_preserved, test_immutable_result, test_deterministic_order |
| DV-R08 | test_missing_target_partial, test_observed_target_partial, test_source_failure_prevents_absence, test_unrelated_failure_prevents_absence, test_unresolved_candidate_prevents_absence, test_invalid_identity_prevents_absence, test_ambiguity_partial_and_failed, test_source_failure_preserves_resolved_reference, test_scope_is_required, test_invalid_scope_rejected |
| DV-R09 | test_new_category, test_ambiguous_normative_pattern_propagates |
| DV-R10 | test_no_io_structure_or_reacquisition, test_compatibility_deferred, test_self_reference_deferred, test_cycles_deferred |

I test di comportamento differito verificano che la risoluzione non incorpori in anticipo validazione di categorie, autoriferimenti o cicli. Le regole DV-R04–05 sono eseguite nel passaggio separato di 10.2. Gli esiti di risoluzione non equivalgono a una qualificazione relazionale o GUI.


### 10.2 Controlli di compatibilità e autoriferimento

La Facade `check_reference_constraints(resolution)` accetta il risultato della fase 10.1 (Dependency Injection) e restituisce una tupla di `ReferenceConstraintCheck` (Immutable Snapshot). Lo stesso `ReferenceResolution` è conservato per identità, evitando copie della sorgente, del target e dei relativi contratti. `RelationConstraintStatus` distingue quattro esiti logici e non contiene livelli di severità. Non è introdotta una dipendenza dallo Structure Validator.

`_check_parent_category` verifica il ruolo e l'applicabilità prima di consultare il target già risolto. L'unico insieme dei padri ammessi è `source.declared_type.parent.categories`; il valore osservato proviene da `target.document.declared_type.category`. Nessun pattern di categoria, controllo sul nome fisico o elenco delle categorie correnti è duplicato. Per `dependsOn` il controllo di categoria del padre non è applicabile; il resolver gestisce già il dominio ordinario. La compatibilità non interpreta un target assente o ambiguo.

`_check_self_reference` si basa sul passaggio di applicabilità già effettuato dal resolver: un risultato con target di tipo `IdentifierResolution` ha superato i controlli preliminari anche se il target non è risolto. L'uguaglianza esatta degli ID scritti accerta l'autoriferimento senza dover scegliere un target in presenza di ambiguità. Un risultato non applicabile o senza evidenza di lookup non permette di affermare la violazione. I due controlli sono valutati separatamente, anche quando il primo produce una violazione.

| Requisito | Prove permanenti in test_reference_constraints.py |
|---|---|
| DV-R01/DV-R10 | test_no_reacquisition_or_resolution, test_misplaced_valid_parent |
| DV-R02 | test_forbidden_parent_not_rechecked, test_invalid_target_not_rechecked, test_invalid_dependency_not_rechecked, test_project_framing_source_not_rechecked, test_competing_source_mappings, test_source_without_declared_category, test_mixed_dependency_list |
| DV-R04 | test_allowed_hierarchy, test_security_decision_parent, test_incompatible_parent, test_wrong_parent_for_decision, test_no_guess_from_target_location, test_wrong_source_location, test_missing_incompatible_identifier, test_ambiguous_parent, test_non_effective_parent, test_depends_on_any_ordinary_category, test_depends_on_missing, test_project_framing_target_not_selected |
| DV-R05 | test_self_parent_two_independent_rules, test_self_parent_partial, test_self_parent_ambiguous_target, test_self_dependency, test_self_dependency_with_duplicate_identity, test_sequence_key_is_not_identity, test_reciprocal_dependencies |
| DV-R06 | test_parent_cycle_detection_deferred (assenza di traversata in questo passaggio) |
| DV-R07 | test_original_object_and_normative_provenance, test_preserve_order_and_immutability |
| DV-R08 | test_missing_in_partial_scope, test_partial_wrong_parent_retained, test_failure_does_not_hide_wrong_parent |
| DV-R09 | test_changed_parent_contract, test_new_category_and_recursive_alternative |

Il passaggio non emette diagnostiche e non percorre il grafo. I risultati positivi sono limitati ai singoli vincoli valutati; la Facade descritta in 10.4 ne aggrega gli esiti con quelli degli altri passaggi.


### 10.3 Riconoscimento dei cicli

`relation_cycles.py` implementa `find_hierarchy_cycles(resolution)`: dal risultato precedente costruisce esclusivamente una mappa temporanea percorso sorgente → (percorso target risolto, riferimento originale), per archi parent applicabili e risolti. La cardinalità locale di un mapping effettivo garantisce al più un padre per nodo. Non è necessario un motore di grafi esterno. Un arco a se stesso non entra nella mappa, perché la stessa violazione è trattata da DV-R05; nessun arco dependsOn è incluso. Le incompatibilità di categoria non eliminano gli archi risolti.

Ogni visita iterativa mantiene una lista del cammino corrente e un dizionario percorso → posizione; l'incontro di un nodo del cammino corrente identifica la porzione ciclica. Un insieme di nodi terminati evita di riesaminare catene e cicli già visitati. L'algoritmo visita ogni nodo una volta (tempo lineare nella mappa, oltre agli ordinamenti per determinismo; memoria lineare), senza limite artificiale di profondità. Il ciclo viene ruotato al percorso minimo, preservando la direzione e gli stessi oggetti `ReferenceResolution`. La tupla dei cicli è ordinata per il primo percorso canonico. Non produce relazioni nuove o diagnostiche.

### 10.4 Facade di validazione e finding

`relation_validation.py` orchestra i tre passaggi senza richiamare Structure Validator o leggere file (Facade, Dependency Injection). Le frozen dataclass in `relation_models.py` rappresentano `HierarchyCycle`, `ProjectRelationsResult`, `RelationFinding` e `RelationEvidence` (Immutable Snapshot). I finding sono derivati da esiti già accertati; i codici di risoluzione non-effective, missing e ambiguous sono distinti, senza introdurre esiti di compatibilità in assenza di un target utilizzabile. Le property scope, coverage_complete e source_failures riferiscono il risultato originale, mentre cycle_complete e complete compongono i limiti di valutazione. Non esiste uno stato implicito di validità dell'indice.

La proiezione delle evidenze prende i fence originali attraverso DocumentRelation e IdentifierOccurrence. Conserva gli indici logici delle occorrenze; i ruoli reference, target ed excluded-target sono espliciti. Per ogni ciclo, i target ordinari coincidono con le sorgenti successive, pertanto le posizioni dei membri non sono duplicate nella tupla di evidenze; le eventuali dichiarazioni escluse sono mantenute. Le origini normative sono quelle dei contratti sorgente e dei target osservati (compreso il contratto speciale per le dichiarazioni escluse), deduplicate per uguaglianza e nell'ordine originale. Il finding mantiene anche i riferimenti originali per ulteriori interrogazioni.

### 10.5 Adattamento diagnostico

`relation_diagnostics.py` realizza l'Adapter verso `ddta_diagnostics.classify`: crea nuovi dizionari di trasporto con code, ruleId, message, field, evidence, normativeOrigins. Ogni evidenza conserva role, projectPath, sourceId, span, identifier, field, blockIndex, itemIndex, targetId ed effective. Il risultato non è un protocollo LSP. Le origini e gli intervalli sono nuove proiezioni JSON senza modifica dei modelli originali. La severità viene gestita soltanto dal Diagnostic Service comune (Strategy di politica esterna).

I due inventari di codici sono disgiunti: si mantengono catalog.yaml/default-policy.yaml per il validatore strutturale e relations-catalog.yaml/relations-default-policy.yaml per quello relazionale. Non vi è una seconda implementazione della classificazione. La separazione permette a ciascun consumatore di selezionare la propria politica; l'integrazione nell'editor potrà usare i due insiemi, senza riscrivere le regole.

| Requisito | Realizzazione e prove permanenti aggiuntive |
|---|---|
| DV-R01/DV-R10 | test_relation_validation: test_facade_runs_each_pass_once, test_no_relations_empty_complete; test_relation_cycles: test_no_second_lookup |
| DV-R02 | test_relation_validation: test_structural_errors_not_duplicated, test_unusable_source_no_relation_finding, test_dependency_duplicates_are_structural; test_relation_cycles: test_forbidden_parent_not_cycle, test_project_framing_not_cycle |
| DV-R03 | test_relation_validation: test_missing_parent, test_missing_depends_on_complete, test_ambiguous_parent, test_ambiguous_dependency_complete, test_non_effective_target |
| DV-R04/DV-R05 | test_relation_validation: test_wrong_parent_category, test_self_parent_no_cycle_duplicate, test_self_dependency, test_self_reference_with_ambiguity |
| DV-R06 | test_relation_cycles: test_two_node_cycle, test_three_node_cycle_with_tail, test_disconnected_cycles_deterministic, test_acyclic_chain, test_dependency_cycles_ignored, test_mixed_edge_roles_not_cycle, test_ambiguous_id_does_not_close_cycle, test_duplicate_source_identifier_not_joined, test_non_effective_target_does_not_close_cycle, test_long_chain_iterative |
| DV-R07 | test_relation_validation: test_excluded_target_evidence, test_cycle_excluded_target_provenance, test_evidence_unicode_crlf, test_same_objects_and_order, test_immutable_result; test_relation_cycles: test_logical_path_order_not_id_order |
| DV-R08 | test_relation_validation: test_partial_empty, test_partial_missing_does_not_fabricate_finding, test_failed_scope_missing_does_not_fabricate, test_unresolved_identity_prevents_absence, test_partial_observed_violation, test_cycle_and_incomplete_other_branch, test_complete_cycle_is_complete_violation, test_explicit_scope_required; test_relation_cycles: test_partial_cycle_is_retained, test_failed_scope_cycle_is_retained |
| DV-R09 | test_relation_cycles: test_recursive_declared_category_cycle, test_recursive_category_chain_allowed |
| DV-R11 | test_relation_diagnostics: test_exact_default_policy, test_catalog_disjoint_from_structure, test_catalog_matches_real_findings, test_json_transport_and_span, test_ambiguity_transport, test_non_effective_transport, test_excluded_target_transport, test_cycle_single_finding_all_members, test_policy_independent_of_logical_status, test_missing_policy_classification, test_transport_detached, test_incomplete_scope_no_invented_diagnostic, test_only_common_classification, test_unknown_policy_code_rejected |

Il validatore relazionale è standalone. La navigazione e la selezione (§11) riutilizzano le sue primitive; l'integrazione dell'API in VS Code e l'aggregazione RDF restano fasi ulteriori.


## 11. Navigazione documentale

### 11.1 Vista di adiacenza e visita direzionale

`navigation.py` riutilizza le Facade `resolve_document_references` e `check_reference_constraints` (Dependency Injection del Document Index). Non usa le Facade dei validatori di progetto. Ogni esito è conservato nella stessa istanza `ReferenceConstraintCheck`; le mappe di adiacenza contengono solo tuple di questi riferimenti, non copie di documenti o nuove dichiarazioni. `MappingProxyType` e le frozen dataclass in `navigation_models.py` realizzano una vista immutabile. Il resolver viene eseguito una volta durante la preparazione; successive visite consultano la vista senza nuova acquisizione o risoluzione. L'eventuale condivisione di una risoluzione già calcolata per altri usi sarà valutata nell'integrazione.

La mappa uscente include tutti i check; quella entrante include quelli con target risolto, usando il percorso preciso del record. La distinzione impedisce di attribuire riferimenti inversi a identità ambigue. La funzione privata `_usable` usa gli esiti del resolver e dei vincoli individuali; non verifica nuovamente categorie, pattern, gerarchia o autoriferimento. In particolare, un padre incompatibile non estende la selezione, ma l'osservazione resta nella vista e tra i check bloccati se esaminata. Le categorie sono pertanto quelle della guida normativa, anche per estensioni.

`walk_documents` usa una coda FIFO e un insieme di percorsi già accodati. Le sorgenti iniziali sono ordinate e deduplicate; la prima visita stabilisce la distanza minima. L'espansione sceglie una sola mappa e un solo ruolo per tutta la visita. Le occorrenze originali attraversate o bloccate restano in ordine di esame. La costruzione delle mappe è lineare nel numero di check, oltre al costo del resolver; ogni visita è lineare rispetto ai nodi raggiunti e alle adiacenze esaminate, oltre all'ordinamento dei seed. Nessuna ricorsione o libreria esterna per grafi. Non è introdotto un algoritmo di inferenza RDF o uno stato globale di validità.

| Requisito | Prove permanenti in test_navigation.py |
|---|---|
| DN-01 | test_original_provenance, test_no_resolution_on_second_walk, test_prepare_uses_shared_passes_once |
| DN-02 | test_ancestors, test_dependencies, test_dependents, test_framing_is_not_a_virtual_relation, test_invalid_direction |
| DN-03 | test_descendants_depth_zero, test_descendants_depth_one, test_descendants_depth_two, test_unlimited_branch, test_ancestor_limit, test_boundary_not_expanded, test_unlimited_no_boundary, test_unknown_seed, test_empty_seed_set, test_string_not_seed_collection, test_invalid_depth |
| DN-04 | test_reciprocal_dependencies, test_diamond_and_multiple_seeds, test_repeated_reference_occurrences, test_deterministic_inputs, test_recursive_hierarchy_cycle, test_long_chain_iterative |
| DN-05 | test_incompatible_parent_both_directions, test_forbidden_parent, test_self_reference, test_ambiguous_target, test_missing_target, test_non_effective_target, test_extension_recursive_parent |
| DN-06 | test_original_provenance, test_immutable_result, test_incomplete_seed_is_retained, test_repeated_reference_occurrences |
| DN-07 | test_partial_target, test_partial_resolved_target, test_source_failure, test_boundary_not_expanded, test_scope_must_be_explicit |

DOC-04B1 introduce la base di navigazione esplicita. Il servizio di selezione metodologica (§11.5) usa tale base e non le sostituisce un secondo algoritmo di risoluzione. Restano fuori la composizione Turtle e l'integrazione LSP.


### 11.2 Composizione di visite e filtri di categoria (DOC-04B2.1)

`selection.py` implementa la Facade `select_documents` senza richiamare il resolver o `walk_documents`. Riceve le esatte istanze dei risultati di visita già disponibili (Dependency Injection); il controllo di appartenenza per identità della vista e dei record previene la combinazione accidentale di revisioni o dichiarazioni di copertura differenti. Il modello non introduce un grafo supplementare. La funzione privata `_canonical_paths` è condivisa con la navigazione per verificare, ordinare e deduplicare una raccolta di percorsi espliciti. L'atto di selezionare un percorso non implica che l'ID dichiarato sia valido o univoco.

Un dizionario locale percorso → contribuzioni raggruppa i visitati nell'ordine degli input. L'unione con i percorsi diretti produce l'insieme candidato; l'ordinamento dei percorsi determina l'ordine finale. La complessità è lineare nel numero di visite fornite, oltre all'ordinamento dei percorsi unici e alla costruzione della allowlist. `_exclusion` consulta il contratto effettivo dichiarato di un record e il flag del documento speciale. Non usa pattern e nomi di categoria propri; non filtra per stato di approvazione, non effettua controlli di conformità e non deriva nature documentali. Le frozen dataclass in `selection_models.py` conservano tuple e riferimenti originali (Immutable Snapshot).

| Requisito | Prove permanenti in test_selection.py |
|---|---|
| DL-01 | test_explicit_paths, test_empty_request_is_empty, test_explicit_whole_scope, test_unknown_path, test_string_not_collection |
| DL-02 | test_vertical_union_no_siblings, test_dependency_expansion_is_explicit, test_no_second_walk_resolution_or_acquisition |
| DL-03 | test_direct_and_walk_evidence, test_repeated_walk_contributions, test_duplicate_identity_retains_physical_paths, test_order_deterministic, test_immutable_selection |
| DL-04 | test_category_filter_after_walk, test_multiple_categories, test_none_and_empty_filter_differ, test_unresolved_declared_category, test_unfiltered_incomplete_record, test_declared_not_filename_or_directory, test_new_category_requires_no_code_change, test_unknown_category, test_string_not_collection |
| DL-05 | test_framing_can_be_retained_independently, test_framing_can_be_excluded, test_no_implicit_framing, test_invalid_framing_flag |
| DL-06 | test_foreign_navigation_rejected, test_foreign_record_rejected, test_foreign_scope_rejected, test_invalid_walk |
| DL-07 | test_partial_and_failure_preserved, test_blocked_and_boundary_retained |

L'incremento DOC-04B2.1 realizza la selezione di sorgenti e il filtro per categoria. Le dichiarazioni YAML del linguaggio normativo non cambiano. La politica per le prospettive basate sulla natura dei documenti richiede dichiarazioni e semantica proprie; non è implementata nei filtri di categoria.


### 11.3 Contratti di natura e prospettive (DOC-04B2.2a)

Il Document Schema Loader supporta esclusivamente la versione 3 del linguaggio normativo. `_read_common` verifica la versione prima di interpretare i campi specifici di v3; acquisisce il dominio `natures` e delega `perspectives` alla funzione `_read_perspectives`. Ogni valore viene verificato con i primitivi di `_RecordReader`. Le mappe di `PerspectiveSchema` e delle nature catturate sono copie private esposte tramite MappingProxyType. Non si introducono classi Python per ogni prospettiva.

`_read_category` acquisisce `NatureSchema` tramite `_read_nature` dopo la compilazione dello schema identificativo e la lettura delle regole parent. I tre modi costituiscono la discriminante dichiarativa della strategia; il comportamento locale è centralizzato in `DocumentTypeSchema.local_nature`, senza catene di condizioni sui nomi delle categorie. L'estrazione usa il pattern già compilato; la mappa esplicita distingue le denominazioni catturate dal dominio delle nature. La risoluzione effettiva di inheritParent è distinta (§11.4) perché necessita di osservazioni di progetto. Non si duplica la verifica delle relazioni.

`_reaching_categories` condivide un calcolo a punto fisso per verificare, separatamente, una possibile catena finita verso una radice della gerarchia e una possibile catena finita verso una natura locale. I rispettivi insiemi iniziali sono differenti e sono condizioni di fattibilità del contratto, non controlli di conformità dei documenti. Le origini normative sono quelle della categoria e del contratto comune. `PerspectiveSchema.origin` è il medesimo SchemaOrigin del contratto comune. Non si tenta di dimostrare universalmente la partecipazione e la copertura di gruppi regex: il mancato valore concreto è rifiutato da local_nature come errore normativo.

| Requisito | Prove permanenti in test_nature_schema.py |
|---|---|
| DS-11 | test_domain_and_rules, test_framing_has_no_ordinary_nature, test_project_metadata_contract_unchanged, test_missing_domain, test_empty_domain, test_duplicate_nature, test_nonstring_nature, test_missing_nature_rule, test_unknown_mode, test_fixed_value_must_be_declared, test_fixed_requires_value, test_fixed_cannot_mix_strategies, test_missing_named_group, test_nonstring_group, test_empty_mapping, test_mapped_nature_must_exist, test_invalid_capture_mapping_value, test_inheritance_forbidden_parent, test_inheritance_no_local_value, test_optional_parent_possible_local_source, test_impossible_inheritance_chain, test_recursive_inheritance_possible |
| DS-12 | test_perspectives, test_empty_profiles, test_unknown_profile_nature, test_duplicate_profile_nature, test_nonall_scalar_primary, test_empty_primary_natures, test_profile_boolean_type, test_unresolved_boolean_type, test_unknown_profile_key, test_missing_profile_key |
| DS-13 | test_local_nature, test_local_nature_invalid_id, test_unmapped_actual_capture, test_optional_capture_not_present, test_named_group_not_hardcoded, test_mapping_is_authoritative |
| DS-14 | test_extension_domain_category_and_profile, test_immutable_new_models, test_origins, test_order_independent_nature_contracts, test_old_version_without_new_fields, test_future_version |

I test precedenti di schema sono adattati unicamente alle aspettative del cambio di versione e le suite degli altri componenti documentali restano invariate. I cinque record ordinari/comune acquisiscono le nuove dichiarazioni, mantenendo le regole preesistenti; il sesto record, Project Framing, resta invariato. La versione corrente del linguaggio (3) e quella di distribuzione Python (0.8.0) sono distinte. Il comportamento di consultazione, selezione, navigazione e validazione già disponibile non viene modificato dall'aggiunta delle strategie. L'applicazione e la tracciabilità delle prospettive sono descritte in §11.5.


### 11.4 Risoluzione effettiva delle nature (DOC-04B2.2b)

La Facade `resolve_document_natures` riceve la vista esplicita
`DocumentNavigation` (Dependency Injection). La fase privata `_observe`
applica `local_nature` al contratto dichiarato e usa le funzioni private
`_usable` e `_resolved_target` della navigazione per valutare l'unico
padre osservato. Non implementa nuovamente le regole del Relations
Validator. Gli errori della specifica non vengono catturati e trasformati
in nature irrisolte.

Il calcolo successivo è un cammino iterativo memoizzato sul grafo funzionale
degli archi di ereditarietà: ogni nodo ha al più un successore. Le
osservazioni terminali inizializzano gli esiti; un dizionario locale delle
posizioni distingue il prefisso del cammino dai membri di un ciclo.
I risultati noti vengono propagati in ordine inverso e riusati dagli
altri cammini. Ogni nodo viene elaborato una volta dopo la sua
osservazione locale; costo lineare rispetto ai record e ai controlli
consultati, al netto delle valutazioni del pattern normativo.
Non si usa la ricorsione né si memorizza una copia dell'intera catena per
ogni documento. I modelli frozen e la mappa privata esposta con
MappingProxyType preservano l'Immutable Snapshot. La consultazione trace
materializza soltanto una catena richiesta, con arresto sui percorsi
già visitati. Ordine pubblico: quello dell'indice.

| Requisito | Prove permanenti in test_nature.py |
|---|---|
| NT-01 | test_local_rules, test_framing, test_framing_with_illegal_identity, test_empty_scope, test_deterministic_order |
| NT-02 | test_written_identity_beats_path, test_no_path_inference, test_invalid_identity, test_duplicate_metadata, test_duplicate_identity_local, test_fixed_child_does_not_inherit, test_unmapped_capture_is_error, test_changed_mapping_is_authoritative, test_new_domain_and_category |
| NT-03 | test_inherit_functional, test_inherit_security, test_inheritance_chain_and_trace, test_partial_observed_parent, test_dependency_not_inheritance |
| NT-04 | test_missing_parent_field, test_nonstring_parent_field, test_missing_parent_target, test_partial_parent_target, test_ambiguous_parent, test_non_effective_parent, test_invalid_parent_id, test_incompatible_parent, test_self_parent, test_missing_optional_parent, test_unresolved_parent_nature |
| NT-05 | test_cycle_and_prefix, test_long_chain_iterative, test_fixed_rule_terminates_inheritance |
| NT-06 | test_original_evidence_and_no_second_resolution, test_inheritance_chain_and_trace, test_deterministic_order, test_immutable, test_unknown_trace |
| NT-07 | test_empty_scope, test_partial_observed_parent, test_partial_parent_target, test_source_failure |

La risoluzione non introduce codici diagnostici né cambia i due validatori.
La risoluzione della natura non altera le dichiarazioni normative YAML. L'applicazione
delle prospettive riusa questo risultato e il servizio di selezione.


### 11.5 Applicazione delle prospettive (DOC-04B2.2c)

`perspective.py` espone la Facade `apply_document_perspective`.
Dependency Injection: il servizio riceve la selezione e lo snapshot
di natura già costruiti; `_check_revision` verifica l'identità della
vista e dei record effettivamente utilizzati. Non combina snapshot
equivalenti ma distinti. `_classify` interpreta i tre campi dichiarativi
di PerspectiveSchema sui candidati iniziali, senza nomi di categoria o
prospettiva cablati nel codice.

I primari vengono fissati prima dell'espansione. Se ancestorContext è
abilitato, si chiama `walk_documents` una volta per primario con direzione
ancestors e profondità illimitata. Si riusa la semantica di navigazione
(in particolare controlli individuali, arresto su ripetizione, evidenze
bloccate), anziché introdurre un secondo algoritmo di visita. Le visite
a partire da ogni singolo primario permettono di mantenere il motivo di
inclusione e la distanza per ognuno di essi. Una sola visita multi-seed
non distinguerebbe contributi e distanze relativi a tutti i primari.

Un dizionario locale raccoglie i contributi di contesto per percorso;
i nuovi item mantengono lo snapshot di natura e l'eventuale item base.
Il ruolo primary ha precedenza su context, che prevale sulla semplice
ritenzione unresolved o sull'esclusione di base/natura. La natura
effettiva non cambia. Project Framing non è un target ordinario nel
resolver condiviso e non viene mai usato come seed. I tipi frozen in
`perspective_models.py` sono un Immutable Snapshot che conserva
riferimenti ai risultati precedenti senza ricopiarne i contenuti.
I contributi contengono le istanze originali della visita e del walk;
i walk restano consultabili anche senza nuovi ascendenti.

Il costo è lineare nella verifica degli input e nella classificazione
dei candidati, oltre all'ordinamento dei percorsi e alla somma dei
costi delle risalite richieste. In progetti con molti primari che condividono
lunghe catene, si ripetono visite intenzionalmente per preservare la
provenienza per primario; il numero di contributi può crescere
proporzionalmente al numero di coppie primario–ascendente. Non si
promettono prestazioni indipendenti dalla dimensione della vista.
Un'eventuale ottimizzazione dovrà preservare tale evidenza.

| Requisito | Prove permanenti in test_perspective.py |
|---|---|
| DP-01 | test_empty_request, test_unknown_profile, test_foreign_navigation_and_scope, test_foreign_selection_record, test_inconsistent_nature_snapshot |
| DP-02 | test_functional_whole_scope, test_security_whole_scope, test_integrated_whole_scope, test_unresolved_retained_only_by_policy, test_unresolved_base_exclusion_is_not_overridden, test_duplicate_local_identity |
| DP-03 | test_narrow_security_selection, test_primary_nature_outside_candidates_is_context, test_context_can_restore_category_exclusion, test_no_primary_no_context, test_no_implicit_context_when_disabled, test_unresolved_ancestor_remains_context, test_context_precedes_unresolved_retention, test_unresolved_candidate_does_not_seed_context, test_primary_remains_primary_with_context, test_explicit_dependency_selection_is_retained, test_dependency_not_context |
| DP-04 | test_framing_respects_explicit_selection, test_framing_excluded, test_framing_is_not_a_context_target |
| DP-05 | test_missing_parent_blocked, test_partial_parent_blocked, test_partial_observed_parent, test_ambiguous_parent, test_incompatible_parent, test_non_effective_parent, test_context_cycle_terminates, test_self_parent_blocked, test_long_ancestor_chain |
| DP-06 | test_original_evidence, test_multiple_primary_contributions, test_order_deterministic, test_immutable_result |
| DP-07 | test_no_reacquisition_or_resolution, test_source_failure, test_partial_parent_blocked, test_partial_observed_parent |
| DP-08 | test_new_profile_and_domain, test_changed_profile_is_authoritative |

Le regole di natura e prospettiva restano indipendenti dalle API di
generazione della distribuzione corrente. La qualificazione GUI,
la composizione Turtle e l'esposizione delle viste nell'editor non
sono implicite nella qualificazione standalone.


## Dominio di generazione degli identificativi (DS-15–16)

La versione 3 aggiunge `IdentityGenerationSchema` a `IdentitySchema`; i
valori sono immutabili, incluse le varianti ordinate. `_read_generation`
riusa i primitivi di `_RecordReader`. Non esegue codice dichiarato e non
introduce un parser di espressioni. Il limite finito di 10.000 alternative
per categoria, la larghezza massima di nove cifre e la sintassi dei due
token sono capacità del linguaggio, non regole riservate a MR/DEC/FR/SR.

`generation_domain` in schema.py riceve lo snapshot intero e restituisce
una tuple immutabile di `IdentityGenerationGroup` (number, sequence_key,
identifiers). Ogni `GeneratedIdentity` contiene identifier e variant
(assente quando non dichiarata). Il dominio è verificato in un solo
passaggio, mediante `IdentitySchema.matches`, `category_for_id`,
`local_nature`, `sequence_key` e il controllo condiviso di componente
portabile. Non si introduce un'inversione regex o un secondo catalogo
di categorie. Il controllo dei nomi e delle chiavi evita collisioni
interne, incluso il nome speciale; il servizio di proposta usa l'indice.
La natura ereditata non è risolta dal loader. L'errore interrompe
l'operazione con la provenienza del contratto coinvolto.

I test permanenti in test_generation_schema.py verificano forma, dominio
reale, estensibilità dichiarativa, consistenza delle chiavi, collisioni,
provenienza e immutabilità. I validatori e le API esistenti non dipendono
dalla generazione. La qualificazione del dominio si effettua quando
richiesta, non al caricamento di una guida destinata alla sola validazione.


## Suggerimento degli identificativi (DG-01–07)

`identifiers.py` espone la funzione `suggest_identifiers`, che riceve
`DocumentIndex` per Dependency Injection. `generation_domain` è l'unico
costruttore del dominio normativo: il nuovo servizio non rilegge la guida.
Le mappe locali chiave→gruppo e alias→gruppo rendono esplicita la
corrispondenza tra quanto osservato e il dominio finito. `_occupancy` usa
`by_sequence`, `by_identifier`, `by_path`, `excluded_paths` e la regola
di chiave originaria per i nomi riconosciuti. Non usa i validatori.

`IdentifierOccupancy` distingue kind (metadata o filename), identifier,
sequence_key, number, project_path, occurrence originale e case_alias.
number assente indica una chiave valida ma priva di ordinale rappresentato,
non un ID da reinterpretare. L'ordine delle evidenze è deterministico
(per percorso, tipo, ID, chiave e numero di fence). Due evidenze
dello stesso numero non lo occupano due volte.

`IdentifierSuggestion` conserva index, category, variant, scope, status,
occupancy, unreadable_metadata, group e proposals. Le property
outside_domain e highest_observed espongono le evidenze pertinenti.
`IdentifierProposal` conserva GeneratedIdentity, project_path costruito
dal contratto e le DocumentRelation originali di find_incoming.
Non contiene un nuovo DocumentRecord o un documento Markdown generato.

Le prove permanenti in test_identifier_suggestions.py coprono DG-01–07:
progressioni, varianti, evidenze concorrenti, alias, incompletezza,
esaurimento, dominio modificato, categoria sintetica, riferimenti entranti,
immutabilità e assenza di accessi fisici. Il modello non introduce un
contatore globale, un servizio di prenotazione o un sistema di cache.
La responsabilità del generatore del testo e quella del consumatore
che eventualmente scrive il file restano distinte.


## Generazione del documento Markdown (DG-08–15)

`generation.py` espone due funzioni, una per documenti ordinari e una
per il documento speciale. Non esiste un template per categoria o un
secondo catalogo di requisiti: la risoluzione delle regole effettive
rimane nel Document Schema Loader. Le funzioni ricevono esplicitamente
lo schema e i valori dell'autore (Dependency Injection).

`metadata_rules.py` estrae da Structure Validator la verifica dei campi
già interpretata da DV-S03. `metadata_violations` restituisce una tuple
ordinata di MetadataViolation (field, code, message) senza coordinate
o severità. Lo Structure Validator conserva i codici pubblici, le
evidenze e la classificazione preesistenti; il generatore usa gli stessi
esiti come errori di ingresso senza invocare un validatore. Non si
duplicano regole di tipo, domini, riferimenti o campi obbligatori.
Il controllo di portabilità di componente è condiviso in path_rules.py:
la verifica delle parti letterali ora comprende il limite conservativo
di 255 byte UTF-8 e 255 unità UTF-16 tanto per la guida quanto per il
nome generato. Il percorso assoluto non è noto al servizio.

Il generatore struttura il testo attraverso i dati ordinati dello
schema; usa PyYAML safe_dump per emettere la mappa in ordine normativo,
con un delimitatore Markdown più lungo delle eventuali sequenze di
backtick emesse. Non implementa un dumper autonomo. La normale
intestazione ATX preserva il testo scritto; se termina con hash,
un delimitatore di chiusura esplicito mantiene l'hash letterale.
L'uscita viene acquisita tramite parse_text e acquire_document,
quindi confrontata con i metadati, le intestazioni e il fence Turtle
previsti; non si costruiscono artificialmente token o coordinate.
L'acquisizione del nuovo testo è una sola e non rilegge l'indice.

`DocumentDraft` (generation_models.py) contiene schema e record,
espone project_path, markdown, category, identifier e metadata come
proprietà. Non rappresenta un file già esistente e non introduce
stato di assegnazione. Le eccezioni normative mantengono le origini
della guida; DocumentGenerationError è un errore della richiesta
con eventuali MetadataViolation, non una diagnostica di progetto.
La verifica strutturale indipendente può essere eseguita sullo
snapshot dello scheletro, mantenendo visibili i requisiti non ancora
soddisfatti, in particolare la cardinalità Verification.

La suite test_document_generation.py verifica DG-08–15 attraverso
la guida reale e modifiche sintetiche:
forme e errori di metadati conformi a DV-S03, categoria e percorso,
sezioni dichiarate e aggiuntive, titolo scritto e round-trip, Turtle
obbligatorio/facoltativo/vietato, specializzazione Project Framing,
selezione di una proposta generata, estensibilità dichiarativa e
immutabilità senza I/O o chiamate ai validatori. Le prove precedenti
verificano che l'estrazione delle regole comuni non cambi le
diagnostiche dello Structure Validator.

## Collaborazione e qualificazione standalone della generazione

L'integrazione avviene mediante le API pubbliche: non si aggiunge una
Facade che scelga automaticamente un identificativo o scriva la fonte.
Il chiamante seleziona il prossimo identificativo e fornisce i metadati
espliciti; per provare la bozza può costruire un nuovo indice con gli
snapshot Markdown originali e quello appena generato. Il vecchio indice
non viene modificato. La struttura e le relazioni vengono controllate
in due operazioni separate.

| Requisiti | Prove di collaborazione in test_generation_workflow.py |
|---|---|
| DG-01, DG-03, DG-07–15 | test_hierarchy_drafts |
| DG-11, DG-15 | test_author_completes_verification |
| DG-03, DG-07, DG-15 | test_proposal_does_not_allocate |
| DG-03, DG-04, DG-07 | test_variants_advance_one_progression |
| DG-04, DG-07, DG-15 | test_stale_alternative_is_not_reserved |
| DG-02, DG-07 | test_incoming_reference_becomes_resolved |
| DG-05, DG-15 | test_incomplete_scope_cannot_authorize_suggestion |
| DS-15–16, DG-01, DG-08–15 | test_declarative_extension_workflow |

Le prove complementano le verifiche di dominio, proposta e generazione
(in particolare gli esiti di DG-06 restano nella suite delle proposte).
Il caso di categoria sintetica cambia prefisso, cartella, primo ordinale e
sezione obbligatoria tramite la sola guida in memoria. I validatori restano
separati e la guida operativa non acquisisce categorie sintetiche.
La regressione standalone viene eseguita da verify_framework.py.
L'integrazione e la qualificazione nell'editor sono separate.

## 14. Turtle Context Builder

Il package documentale usa il servizio comune `ddta_rdf` come dipendenza,
senza accedere al parser RDFLib interno, al Workspace o ai validatori.
La Facade espone due funzioni: `compose_document_context` (selezione oppure
prospettiva) e `compose_project_context` (sorgenti esplicite).

`turtle_context.py` verifica il percorso originale e la coerenza dell'istanza
Markdown; quando la raccolta dei contributi non è fornita delega
l'acquisizione al servizio comune fornendo la stessa istanza Markdown.
La raccolta preacquisita è Dependency Injection: non viene ricostruita,
né integrata con parsing implicito. Il percorso assoluto di progetto viene
risolto dal chiamante; il compositore usa un'associazione lessicale con il
percorso logico e non accede al filesystem.

`turtle_context_models.py` contiene gli Immutable Snapshot:
`ContextSource` conserva ruolo, percorso, record e contributo RDF; `TripleOrigin`
conserva il contributo di regione e la tripla, proiettando le sue occorrenze
esatte. `TurtleContext` conserva il risultato di selezione originale,
un tuple di sorgenti ordinato per percorso, la mappa immutabile tripla-origini
e gli errori di acquisizione del perimetro. La composizione visita una sola
volta tutte le regioni valide e non condivide un grafo RDFLib mutabile.
La tabella inversa coalesca le triple RDF uguali ma mai le provenienze;
le occorrenze nella stessa regione vengono conservate. I blank node delle
regioni provengono dal parser comune; un'identità accidentalmente condivisa
tra regioni è rifiutata. Prefissi testuali e IRI relativi non vengono
reinterpretati dal compositore.

`rdf_complete` riguarda esclusivamente la disponibilità RDF delle sorgenti
incluse. `graph()` richiede tale completezza; `available_graph()` è una
consultazione esplicitamente parziale delle sole sorgenti complete.
`origins(triple)` interroga la stessa unione disponibile, anche quando il
contesto è incompleto. La selezione conserva i propri walk con confini e
archi bloccati, la risoluzione e i record esclusi. In modalità progetto la
completezza del perimetro è dichiarata dal chiamante; i fallimenti trascorrono
come sorgenti indisponibili, non come documenti fittizi.

| Requisiti | Test permanenti in test_turtle_context.py |
|---|---|
| TC-01 | test_explicit_selected_union, test_unselected_cache_entries_ignored |
| TC-02 | test_duplicate_provenances, test_region_fallback_and_immutability, test_independent_blank_nodes_and_relative_iris, test_reject_inconsistent_blank_scope |
| TC-03 | test_perspective_roles, test_unresolved_perspective_role, test_boundary_preserved |
| TC-04 | test_empty_selection, test_empty_source_is_ready, test_region_fallback_and_immutability |
| TC-05 | test_reuse_exact_source, test_acquire_from_existing_markdown, test_missing_supplied_source_no_fallback, test_stale_source, test_equal_but_independent_revision, test_wrong_physical_path |
| TC-06 | test_missing_supplied_source_no_fallback, test_incomplete_document_excluded_atomically, test_open_fence, test_coverage_separate_from_rdf |
| TC-07 | test_project_context, test_project_failure, test_project_invalid_paths_and_scope |

## Viste RDF: proiezione, interrogazione ed esportazione

`turtle_view.py` implementa la proiezione documentale, non un nuovo
motore RDF. `select_turtle_view` riceve un TurtleContext immutabile,
verifica la completezza richiesta e delega l'eventuale query a
`ddta_rdf.select_triples`. Il risultato `TurtleView` conserva il contesto
originale, il sottoinsieme immutabile, la query e la scelta esplicita
sulle sorgenti incomplete. La funzione `origins` limita la consultazione
alle asserzioni conservate e delega al contesto le provenienze originali;
non ricostruisce le posizioni dai termini o dal Turtle esportato.
Il metodo `graph` restituisce una copia indipendente.

La Facade pubblica espone `export_turtle_view`, che delega al servizio
comune `serialize_turtle` e non apre file. I ruoli primario/contestuale,
le lacune e le revisioni restano nel contesto, non diventano triple del
modello. La query è una selezione di asserzioni esistenti, non
un'elaborazione semantica che genera nuove asserzioni. Un query
result vuoto non riporta automaticamente al grafo iniziale.
I test permanenti TV-01–04 sono in `tests/test_turtle_view.py`.

## Integrazione opzionale nel Workspace

Il contratto documentale può essere utilizzato in modalità standalone
oppure dal Language Server unico DDTA. La metodologia resta opzionale.
L'Adapter del Workspace (VS-DOCS-01–05) costruisce l'indice a partire
dai medesimi MarkdownDocument del servizio RDF comune, senza importare
Workspace nel Documentation Tool. L'Adapter conserva insieme revisioni
e perimetro; i servizi documentali non interpretano configurazioni
dell'editor né acquisiscono buffer. I dettagli sono nella guida
[VS Code Internals](../../vscode-tool/docs/DDTA_VSCODE_INTERNALS.md).

## DOC-05B — Context selection

`context_selection.py` espone record immutabili `DocumentTreeNode`, `DocumentTree` e `ContextSelection`. La funzione di proiezione usa `DocumentNavigation`, i predicati `_usable` e `_resolved_target` condivisi con la navigazione e `find_hierarchy_cycles(resolution)`. I nodi mantengono le osservazioni dei padri anche quando l’arco non è proiettato. Un padre non rappresentato come relazione perché non stringa è distinto da un padre non dichiarato. Il percorso logico, non l’identificativo, è la chiave del nodo. La proiezione taglia gli archi dei membri ciclici, quindi l’esplorazione della foresta non richiede un ulteriore rilevatore di cicli. `select_default_context` e `select_tree_documents` delegano la materializzazione degli insiemi al servizio `select_documents`; la selezione conserva la stessa istanza di navigazione. Non ci sono nuove dipendenze da RDF, Markdown parser o LSP. Test permanenti: `tests/test_context_selection.py` (DOC05-C01–C03). Il controller VS Code riutilizza questo servizio mediante il contratto LSP; le verifiche di presentazione sono distinte dai test del servizio.


## DOC-05C — Esportazione Turtle leggibile

DOC-05C: export_turtle_view raccoglie i binding delle sole origini delle triple della vista e delega tutta la scelta degli alias, la canonicalizzazione e la serializzazione al servizio comune RDF-E03. La proiezione non rilegge le fonti e non rimappa le provenienze. Test permanente: test_export_uses_only_contributing_bindings in test_turtle_view.py.

### Politica contestuale (DOC-05E.1b)

La selezione del default espone quattro parametri keyword-only validati.
La visita limitata dei discendenti e l'espansione esplicita dei rami
riusano _subtree_paths, sulla foresta proiettata già osservata. Il
servizio select_documents materializza l'unione senza duplicazioni.
La catena irrisolta rimane bloccante anche se gli antenati sono esclusi.
Le radici non diventano fratelli e non si seguono dipendenze trasversali.
Il modulo non legge il progetto YAML e non conosce il client.


### DOC-05E.4 — text_view

compose_document_text(selection, tree) richiede identità della navigazione
catturata, usa i nodi già risolti della foresta e proietta solo i percorsi
di DocumentSelection.documents. La visita preorder serve esclusivamente
all'ordine di lettura. Non rifà la risoluzione di parent o dependsOn.
TextDocument e TextSection sono record immutabili. Gli intervalli
di corpo provengono dalle intestazioni già riconosciute in MarkdownDocument;
la composizione usa extract e le span dei fence tecnici, conserva le
sottosezioni e il testo non strutturato. Il delimitatore per eventuale
fence non tecnico top-level incompleto è un'indicazione di presentazione,
non una correzione del file. Nessuna dipendenza da RDFLib o dai motori.
