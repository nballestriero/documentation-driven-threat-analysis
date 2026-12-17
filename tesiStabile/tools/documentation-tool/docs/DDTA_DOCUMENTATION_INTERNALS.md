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
