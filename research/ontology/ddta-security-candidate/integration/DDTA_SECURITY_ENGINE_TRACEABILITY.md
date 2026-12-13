# DDTA — Security Engine: tracciabilità SE-06A

Checkpoint pubblicato: `ecc9228` (13 dicembre 2026). Evidenza Windows: 261 test in 21 suite, 481 file baseline e 7 servizi comuni verificati; commit SE-05 di 11 file. Questa è una matrice di revisione del candidato, non una certificazione né una modifica delle specifiche normative.

## Metodo e fonti

Fonti: `ontologies/security/DDTA_SECURITY.md`, `DDTA_SECURITY_ANALYSIS.md`, `DDTA_SECURITY_SPECIALIST_STANDARD.md`, `DDTA_SECURITY_POLICIES.md`, `evaluation/manifest.yaml`, regole/query/politiche eseguibili; guide `integration/SE*_README.md`, `FUNCTIONAL_PATHS_README.md`, `PROCESS_CONSOLIDATION_README.md`; sorgenti dell'overlay e test. I riferimenti Python abbreviati sono relativi a `integration/overlay/tools/security-tool/ddta_security/`; regole e query a `ontologies/security/evaluation/`. I test sono relativi a `integration/`. I riferimenti a `ddta_workspace` appartengono al servizio editor comune.

Sono stati confrontati i 24 hash SE-04/05 derivati dai manifest precedenti con il candidato locale. L'inventario dei test deriva dall'AST dei 21 file e il totale coincide con il log Windows; non è una nuova esecuzione. Le associazioni nella matrice sono rappresentative, non una misura di copertura delle istruzioni o una prova formale. Le colonne evidenziano espressamente la mancanza di prove dedicate. I documenti R2/R3/R4 conservano il contesto storico e non vengono riscritti.

Stati: **Verificato nel profilo** = evidenza positiva/negativa pertinente nel log precedente; **Parziale** = confine operativo o d'integrazione; **Codice presente; prove parziali** = controllo leggibile ma non tutte le varianti hanno prova dedicata identificata; **Ritirato** = scelta esplicita, non backlog; **Storico / non integrato** = precedente esperimento o attività esterna al candidato.

## Matrice regola — implementazione — test

| Riferimento | Significato | Implementazione | Prove rappresentative | Stato | Limite |
| --- | --- | --- | --- | --- | --- |
| SEC-01 / SEC-06 | Goal autonomi e vocabolario estendibile | DDTA_SECURITY.md; specialist.validate_knowledge; knowledge.acquire | `test_se03.py::test_specialist_extension`; `test_se04b.py::test_new_goal`; `test_stage041.py::test_new_specialist_term_without_editor_change` | Verificato nel profilo | Non prova la correttezza scientifica di nuovi goal; Availability non ha una prova operativa dedicata qui identificata. |
| SEC-02 / EXT-07 | Requisito puntuale, separazione Contract/elemento; authoring | specialist.validate_project; GoalEvaluator.points/evaluate; evaluate_requirements | `test_stage041.py::test_contract_goal_authoring`; `test_se04a.py::test_aggregate_distinct`; `test_se04a.py::test_no_scope_invention`; `test_se04a.py::test_no_requirements_and_determinism`; `test_coverage_authoring.py::test_project_declaration` | Parziale | Target ammessi dall’authoring non implicano punti operativi disponibili: notEvaluated quando assenti. |
| SEC-03 / EXT-01–02 | Effetto identificato e un goal | specialist.validate_knowledge; interpreter.interpret | `test_coverage_authoring.py::test_wrong_subject`; `test_se03.py::test_specialist_extension` | Codice presente; prove parziali | Non identificati test negativi dedicati per ogni cardinalità e IRI: completare verifica in SE-06B. |
| SEC-04 / EXT-03–05 | Applicazione e rimozione dichiarate sui tipi, target di riferimento e inversa | specialist.validate_knowledge; output_references; target_references; inverse; Resolvers.reference_target/inverse_removal | `test_se03.py::test_ambiguous_elements`; `test_se03.py::test_disconnected_inverse`; `test_se032.py::test_nested_removal`; `test_se032.py::test_duplicate_path`; `test_se032b.py::test_complete`; `test_se032b.py::test_independent_effect` | Codice presente; prove parziali | Le prove operative non sostituiscono test negativi dedicati per tutte le dichiarazioni specialistiche invalide. |
| SEC-05 / EXT-06 | Protezione di risorsa separata dalla rappresentazione | specialist.validate_knowledge; SEC-R4-*; GoalEvaluator._context | `test_stage041.py::test_bad_specialist_isolated`; `test_se03.py::test_context_not_intrinsic`; `test_se03.py::test_store_context`; `test_se04a.py::test_resource`; `test_se04a.py::test_context_is_local` | Verificato nel profilo | — |
| SEC-07 / EXT-09 | Copertura dichiarata, opzionale, singola, target/descendenti | specialist.validate_knowledge; SEC-R6-*; Resolvers.included_descendants/target_only | `test_coverage_authoring.py::test_vocabulary`; `test_coverage_authoring.py::test_optional`; `test_coverage_authoring.py::test_modes`; `test_coverage_authoring.py::test_multiple`; `test_coverage_authoring.py::test_invalid_mode`; `test_coverage_authoring.py::test_extensible_vocabulary`; `test_coverage_execution.py::test_descendants`; `test_coverage_execution.py::test_selective`; `test_coverage_execution.py::test_target_only`; `test_coverage_execution.py::test_unknown`; `test_coverage_execution.py::test_overlap`; `test_coverage_execution.py::test_whole_contract` | Verificato nel profilo | Nuova modalità ammessa non significa algoritmo disponibile. |
| SEC-EXT-08 | Nuovi effetti e goal senza dipendenza da CRYPTOGRAPHY | knowledge.acquire; interpreter.analyze; rule catalog | `test_se02.py::test_new_specialist_without_cryptography`; `test_se02.py::test_add_rule_without_python_change`; `test_se03.py::test_specialist_extension`; `test_functional_paths.py::test_generic_specialist`; `test_se04c.py::test_generic_specialist` | Verificato nel profilo | Estensione entro resolver, operatori e ambiti esistenti. |
| SEC-R1 | Materializzazione delle dichiarazioni | interpreter.analyze; query_context.query_dataset | `test_se02.py::test_actual_rdf_queries`; `test_se02.py::test_project_and_knowledge_roles`; `test_se03.py::test_variants` | Verificato nel profilo | Contributi ideali, non verifica del codice applicativo. |
| SEC-R2 | Binding effetto concreto | rules/SEC-R2.yaml; queries/function-effect.rq; Resolvers.reference_target | `test_se03.py::test_ambiguous_elements`; `test_se03.py::test_ambiguous_outputs`; `test_se032.py::test_nested_output`; `test_se032.py::test_cyclic_composition`; `test_se04a.py::test_aggregate_local_binding` | Verificato nel profilo | — |
| SEC-R3 | Preservazione automatica ritirata | semantics.load_semantics; nessuna regola nel catalogo | `test_se02.py::test_catalog`; `test_se02.py::test_unknown_operator`; `test_functional_paths.py::test_distinct_derived_representation` | Ritirato | Non ripristinare preserve né un concetto di copia. |
| SEC-R4-CHANNEL | Transito documentato | rules/SEC-R4-CHANNEL.yaml; queries/channel-goal.rq; Resolvers.transit_occurrences | `test_se032.py::test_nested_channel`; `test_se04a.py::test_unresolved_transit`; `test_se04a.py::test_context_is_local`; `test_se04b.py::test_ambiguous_channel` | Verificato nel profilo | — |
| SEC-R4-RESOURCE | Contributo della risorsa | rules/SEC-R4-RESOURCE.yaml; queries/resource-goal.rq | `test_se04a.py::test_resource`; `test_se03.py::test_context_not_intrinsic` | Verificato nel profilo | — |
| SEC-R4-STORE | Contributo locale al contenuto | rules/SEC-R4-STORE.yaml; queries/store-content.rq; occurrences.access_issues | `test_se02.py::test_store_goal_query`; `test_se04a.py::test_stored`; `test_se04a.py::test_unprotected_store`; `test_se034.py::test_isolation` | Parziale | Continuità intrinseca attraverso accessi DATA non qualificata in generale. |
| SEC-R5 | Rimozione specifica con origine univoca | rules/SEC-R5.yaml; queries/removal-effect.rq; Resolvers.inverse_removal; occurrences.complete_contract_derivation | `test_se032.py::test_no_parent_inference`; `test_se032.py::test_no_implicit_whole_contract_removal`; `test_se032b.py::test_ambiguous_derivation`; `test_se032b.py::test_changed_structure`; `test_se032b.py::test_complete`; `test_se032b.py::test_partial`; `test_se032b.py::test_same_members_different_contract`; `test_se04a.py::test_removal_does_not_transfer` | Parziale | Profilo conservativo; non simulazione runtime né trasformazioni arbitrarie. |
| SEC-R6-DESCENDANTS | Copertura derivata con origine e percorso | rules/SEC-R6-DESCENDANTS.yaml; queries/coverage-descendants.rq; Resolvers.included_descendants | `test_coverage_execution.py::test_ambiguous_occurrence`; `test_coverage_execution.py::test_payload_links`; `test_coverage_execution.py::test_overlap`; `test_coverage_execution.py::test_selective` | Verificato nel profilo | — |
| SEC-R6-TARGET | Nessuna estensione oltre target | rules/SEC-R6-TARGET.yaml; queries/coverage-target.rq; Resolvers.target_only | `test_coverage_execution.py::test_target_only`; `test_coverage_execution.py::test_unknown` | Verificato nel profilo | — |
| SEC-POL-01 | Identità, goal, pattern e ambito | policies.parse_policies; knowledge.acquire | `test_stage041.py::test_duplicate_policy_id`; `test_stage041.py::test_bad_policy_isolated_and_repaired`; `test_se04b.py::test_new_goal` | Verificato nel profilo | — |
| SEC-POL-02 | Selezione dei binding | pattern_requirements.evaluate_policies | `test_se04b.py::test_filter`; `test_se04b.py::test_new_and_repaired`; `test_se04b.py::test_duplicate` | Verificato nel profilo | — |
| SEC-POL-03 | Transito distinto da percorso | pattern_requirements.evaluate_policy_scope/_upstream_path; GoalEvaluator.evaluate_scope | `test_se04b.py::test_long_path`; `test_se04b.py::test_path_not_transit`; `test_se04b.py::test_ambiguous_channel`; `test_se04b.py::test_no_exchange` | Parziale | Percorsi documentati univoci; non ricerca esaustiva di percorsi arbitrari. |
| SEC-POL-04 | Evidenza a monte, contesto locale | GoalEvaluator._representation/_context; pattern_requirements._upstream_path | `test_se04b.py::test_ambiguous_upstream`; `test_se04b.py::test_variants`; `test_se04a.py::test_context_is_local`; `test_se04a.py::test_independent_occurrence`; `test_functional_paths.py::test_distinct_derived_representation` | Verificato nel profilo | — |
| SEC-POL-05 | Provenienza e stati distinti | pattern_requirements.evaluate_policies; semantics.validate_payload; diagnostics.collect_findings | `test_se04b.py::test_native_match_provenance`; `test_se04b.py::test_no_match`; `test_se02.py::test_no_match_without_fictitious_target`; `test_se02.py::test_distinct_policy_match_metadata`; `test_se05a.py::test_pattern_anchors` | Parziale | Worker/aggiornamento editor end-to-end rinviato a SE-07. |
| SEC-POL-06 | Nuove politiche senza modifica Python nel profilo | knowledge.acquire; policies.parse_policies; pattern_requirements.evaluate_policies | `test_se04b.py::test_new_and_repaired`; `test_se04b.py::test_new_goal`; `test_stage041.py::test_policy_change_revision` | Verificato nel profilo | — |
| SE-02 / SE-L01–13 | Catalogo, snapshot, query, schema e resolver | semantics.load_semantics/validate_payload; query_context.query_dataset | `test_se02.py::test_catalog`; `test_se02.py::test_immutable_snapshot`; `test_se02.py::test_invalid_queries`; `test_se02.py::test_unknown_resolver`; `test_se02.py::test_add_rule_without_python_change`; `test_se02.py::test_missing_query`; `test_se02.py::test_invalid_policy`; `test_se02.py::test_dangling_evidence`; `test_se02.py::test_schema_version` | Verificato nel profilo | Riferimenti rappresentativi; inventario completo in appendice. |
| SE-03 / SE-I01–11 | Interpretazione dichiarativa e osservazioni | interpreter.interpret/analyze; Resolvers | `test_se03.py::test_variants`; `test_se03.py::test_determinism`; `test_se03.py::test_missing_service`; `test_se03.py::test_external_rule_duplicate`; `test_se03.py::test_no_requirements` | Verificato nel profilo | — |
| SE-04A | Valutazione puntuale con criteri esterni | goal_evaluation.GoalEvaluator; interpreter.analyze_goals | `test_se04a.py::test_policies`; `test_se04a.py::test_ambiguous_binding`; `test_se04a.py::test_evidence_unchanged`; `test_se04a.py::test_independent_goal`; `test_se04a.py::test_disconnected` | Parziale | contradicted non generato dal valutatore; stored e aggregati nel profilo supportato. |
| SE-033–035D / FUNCTIONAL_PATHS | Percorsi e ipotesi funzionali distinte | path_analysis.analyze_paths; functional_paths.analyze_functional_path; servizio comune ddta_process_paths | `test_se033.py::test_xor`; `test_se033.py::test_cycle`; `test_se033.py::test_invocation`; `test_process_consolidation.py::test_wait`; `test_process_consolidation.py::test_end_branch`; `test_process_consolidation.py::test_independent_entries`; `test_se035b.py::test_residual`; `test_se035b.py::test_criterion`; `test_se035c.py::test_recursive`; `test_se035c.py::test_composition`; `test_functional_paths.py::test_no_precedence`; `test_functional_paths.py::test_no_data_correspondence`; `test_functional_paths.py::test_inverse_in_wrong_branch` | Parziale | Nessuna esecuzione temporale, cicli non enumerati, chiamate annidate non appiattite. |
| SE-04C | Valutazione separata modello, percorso, ipotesi funzionale | path_goals.evaluate_path_scope; path_analysis.analyze_paths; functional_paths.analyze_functional_path | `test_se04c.py::test_conditional`; `test_se04c.py::test_wrong_branch`; `test_se04c.py::test_same_target_different_coverage`; `test_se04c.py::test_native_transit_match`; `test_se04c.py::test_incomplete_and_repeated`; `test_se04c.py::test_partial_group_scope`; `test_se04c.py::test_opt_in_and_model_equivalence` | Parziale | Nessuna fusione dello stato di accesso e funzionale; fattibilità ignota. |
| SE-05A / DG-EVD / DG-CLS | Finding, classificazione, protocollo | diagnostics.collect_findings/diagnose; SecurityDiagnosticAdapter | `test_se05a.py::test_explicit_anchor`; `test_se05a.py::test_policies`; `test_se05a.py::test_missing_classification`; `test_se05a.py::test_contradiction_only_explicit`; `test_se05a.py::test_no_match`; `test_se05a.py::test_omitted_requirement` | Verificato nel profilo | — |
| SE-05B / VS-LOC | Localizzazione generica | ddta_workspace.source_locator.locate; engine_results.project_findings; lsp_server.Server.publish | `test_se05b.py::test_exact_markdown_and_related`; `test_se05b.py::test_inferred_requirement`; `test_se05b.py::test_pattern_anchors`; `test_se05b.py::test_revision_and_relocation`; `test_se05b.py::test_unlocated_evidence_preserved`; `test_se05b.py::test_document_level_fallback` | Parziale | Nessun worker SECURITY attivo o client VS Code; niente coordinate inventate. |
| SE-05C | Osservazioni di analisi separate dai goal | diagnostics.collect_observations; diagnostic-catalog.yaml; diagnostic-default.yaml; diagnostic-review.yaml | `test_se05c.py::test_rule_ambiguity`; `test_se05c.py::test_rule_unresolved`; `test_se05c.py::test_access_scope`; `test_se05c.py::test_incomplete_path`; `test_se05c.py::test_missing_entry`; `test_se05c.py::test_functional_limit`; `test_se05c.py::test_policy_and_compatibility`; `test_se05c.py::test_unlocated_and_unknown_service` | Verificato nel profilo | Opt-in include_analysis_issues=True; non intercetta errori che interrompono l’analisi. |
| Analisi §5 — mapping esterni | Riuso delle fonti esterne | review/verify_r3.py; mapping/; verification/REPORT_R3.md | Nessuna prova dedicata identificata | Storico / non integrato | Nessuna esplorazione generale automatica nel motore attuale; nessuna prova nella suite cumulativa identificata. |

## Lacune da verificare in SE-06B/C

- Verificare singolarmente le cardinalità/IRI/target/inversa di SEC-EXT-01–05 con casi negativi di authoring, distinguendoli dai test di risoluzione operativa. Non dichiarare una lacuna di implementazione solo perché manca una prova dedicata.
- Verificare i servizi effettivamente importati (materializzatore, Contracts, Patterns, diagnostica e PROCESS), il contratto di snapshot e gli standard PEP concordati. Questa matrice non è un audit completo delle dipendenze o dei docstring.
- Verificare la regressione degli altri strumenti DDTA in SE-06C: il totale 261 riguarda le suite del candidato e non tutte le suite della baseline.
- Verificare in SE-07 il worker reale e la selezione delle policy, le revisioni dei buffer, la disattivazione indipendente del motore e la pubblicazione LSP. Le prove SE-05B esercitano il publisher, non l'intero client/worker.
- Non introdurre nuovi goal, semantiche di copertura, inferenze runtime, mapping automatici o nuovi costrutti PROCESS per chiudere questa revisione. Correggere solo difformità rispetto al perimetro concordato.

## Appendice — inventario dei test del checkpoint

Nomi estratti dai sorgenti Python. Per `test_se035d.py` il log Windows usa output compatto; i nomi provengono dal sorgente e il conteggio dal log. L'inventario non implica associazione individuale completa a una regola normativa.

### `test_coverage_authoring.py` — 8

- `test_extensible_vocabulary`
- `test_invalid_mode`
- `test_modes`
- `test_multiple`
- `test_optional`
- `test_project_declaration`
- `test_vocabulary`
- `test_wrong_subject`

### `test_coverage_execution.py` — 10

- `test_ambiguous_occurrence`
- `test_cryptography`
- `test_descendants`
- `test_integrity`
- `test_overlap`
- `test_payload_links`
- `test_selective`
- `test_target_only`
- `test_unknown`
- `test_whole_contract`

### `test_functional_paths.py` — 19

- `test_alternatives`
- `test_common_encryption`
- `test_derived_coverage_reference`
- `test_determinism`
- `test_distinct_derived_representation`
- `test_generic_specialist`
- `test_ideal_chain`
- `test_immutable`
- `test_incomplete`
- `test_invalid_target`
- `test_inverse_in_wrong_branch`
- `test_multiple_and_missing`
- `test_no_data_correspondence`
- `test_no_inference_from_containment`
- `test_no_precedence`
- `test_order_alignment`
- `test_repeated_and_multiple`
- `test_two_realizations_of_one_function`
- `test_unrelated_functions_not_imported`

### `test_process_consolidation.py` — 8

- `test_completion_outside_group`
- `test_condition_outside_decision`
- `test_end_branch`
- `test_end_process_successor`
- `test_group_condition`
- `test_independent_entries`
- `test_participant_metadata`
- `test_wait`

### `test_se02.py` — 35

- `test_actual_rdf_queries`
- `test_add_rule_without_python_change`
- `test_alternate_default`
- `test_bad_default`
- `test_bad_resolver_input`
- `test_canonical_duplicate_path`
- `test_catalog`
- `test_context_transport`
- `test_covered_requires_points`
- `test_dangling_evidence`
- `test_distinct_policy_match_metadata`
- `test_duplicate_evidence`
- `test_duplicate_policy_id`
- `test_duplicate_rule_id`
- `test_duplicate_yaml_keys`
- `test_external_paths`
- `test_immutable_snapshot`
- `test_independent_evidence`
- `test_invalid_policy`
- `test_invalid_queries`
- `test_legacy_config_without_catalog`
- `test_missing_query`
- `test_new_specialist_without_cryptography`
- `test_no_invented_context_effect`
- `test_no_match_without_fictitious_target`
- `test_phase_and_resolution`
- `test_policy_selection`
- `test_project_and_knowledge_roles`
- `test_query_change_isolated_and_repaired`
- `test_resolver_output_collision`
- `test_schema_version`
- `test_store_goal_query`
- `test_unknown_operator`
- `test_unknown_resolver`
- `test_unprojected_output`

### `test_se03.py` — 11

- `test_ambiguous_elements`
- `test_ambiguous_outputs`
- `test_context_not_intrinsic`
- `test_determinism`
- `test_disconnected_inverse`
- `test_external_rule_duplicate`
- `test_missing_service`
- `test_no_requirements`
- `test_specialist_extension`
- `test_store_context`
- `test_variants`

### `test_se032.py` — 8

- `test_aggregate_element_removal`
- `test_cyclic_composition`
- `test_duplicate_path`
- `test_nested_channel`
- `test_nested_output`
- `test_nested_removal`
- `test_no_implicit_whole_contract_removal`
- `test_no_parent_inference`

### `test_se032b.py` — 8

- `test_ambiguous_derivation`
- `test_changed_structure`
- `test_complete`
- `test_disconnected`
- `test_independent_effect`
- `test_origin_validation`
- `test_partial`
- `test_same_members_different_contract`

### `test_se033.py` — 16

- `test_concurrent`
- `test_cycle`
- `test_immutable`
- `test_invalid_binary`
- `test_invocation`
- `test_leaf`
- `test_linear`
- `test_materialized`
- `test_missing_entry`
- `test_multiple_entries`
- `test_ordinary_fork`
- `test_outside`
- `test_plate_fixture`
- `test_same_destination`
- `test_unqualified`
- `test_xor`

### `test_se034.py` — 9

- `test_determinism`
- `test_function_not_step`
- `test_handoffs`
- `test_incomplete`
- `test_isolation`
- `test_missing_entry`
- `test_no_invented_handoff`
- `test_realizes_not_occurrence`
- `test_same_destination`

### `test_se035a.py` — 12

- `test_all`
- `test_any`
- `test_both_accesses`
- `test_criterion`
- `test_full_threshold`
- `test_invalid_count`
- `test_invoked_participant`
- `test_outside_participant`
- `test_partial`
- `test_participant_link`
- `test_scoped_projection`
- `test_three`

### `test_se035b.py` — 10

- `test_any`
- `test_complex_residual`
- `test_criterion`
- `test_immutable`
- `test_invalid_thresholds`
- `test_partial_evidence`
- `test_projection`
- `test_residual`
- `test_threshold_identity`
- `test_two_of_three`

### `test_se035c.py` — 13

- `test_branch_specific`
- `test_composition`
- `test_containment_not_call`
- `test_determinism`
- `test_invalid_call`
- `test_local`
- `test_missing_child_entry`
- `test_nested`
- `test_plate`
- `test_recursive`
- `test_reused_callee`
- `test_security_projection`
- `test_self_call`

### `test_se035d.py` — 6

- `test_acyclic`
- `test_composition`
- `test_determinism`
- `test_region`
- `test_self_loop`
- `test_two_regions`

### `test_se04a.py` — 16

- `test_aggregate_distinct`
- `test_aggregate_local_binding`
- `test_ambiguous_binding`
- `test_context_is_local`
- `test_disconnected`
- `test_evidence_unchanged`
- `test_independent_goal`
- `test_independent_occurrence`
- `test_no_requirements_and_determinism`
- `test_no_scope_invention`
- `test_policies`
- `test_removal_does_not_transfer`
- `test_resource`
- `test_stored`
- `test_unprotected_store`
- `test_unresolved_transit`

### `test_se04b.py` — 13

- `test_additive_immutable`
- `test_ambiguous_channel`
- `test_ambiguous_upstream`
- `test_duplicate`
- `test_filter`
- `test_long_path`
- `test_native_match_provenance`
- `test_new_and_repaired`
- `test_new_goal`
- `test_no_exchange`
- `test_no_match`
- `test_path_not_transit`
- `test_variants`

### `test_se04c.py` — 13

- `test_common_encryption`
- `test_conditional`
- `test_distinct_derived_representation`
- `test_generic_specialist`
- `test_incomplete_and_repeated`
- `test_local_access_scope`
- `test_missing_precedence`
- `test_native_functional_pattern`
- `test_native_transit_match`
- `test_opt_in_and_model_equivalence`
- `test_partial_group_scope`
- `test_same_target_different_coverage`
- `test_wrong_branch`

### `test_se05a.py` — 11

- `test_candidates`
- `test_contradiction_only_explicit`
- `test_covered_and_no_requirements`
- `test_explicit_anchor`
- `test_immutable_and_deterministic`
- `test_missing_classification`
- `test_no_match`
- `test_no_scope_invention`
- `test_omitted_requirement`
- `test_pattern_anchors`
- `test_policies`

### `test_se05b.py` — 9

- `test_document_level_fallback`
- `test_duplicate_and_knowledge_isolation`
- `test_exact_markdown_and_related`
- `test_inferred_requirement`
- `test_path_scope_and_context`
- `test_pattern_anchors`
- `test_policy_independent_position`
- `test_revision_and_relocation`
- `test_unlocated_evidence_preserved`

### `test_se05c.py` — 8

- `test_access_scope`
- `test_functional_limit`
- `test_incomplete_path`
- `test_missing_entry`
- `test_policy_and_compatibility`
- `test_rule_ambiguity`
- `test_rule_unresolved`
- `test_unlocated_and_unknown_service`

### `test_stage041.py` — 18

- `test_acquisition`
- `test_bad_policy_isolated_and_repaired`
- `test_bad_specialist_isolated`
- `test_completion_class`
- `test_completion_contract_goal`
- `test_completion_goal`
- `test_completion_relation`
- `test_completion_resource_type`
- `test_contract_goal_authoring`
- `test_disabled_security`
- `test_duplicate_policy_id`
- `test_immutable_transport`
- `test_independent_worker_engines`
- `test_model_edit_does_not_reload_knowledge`
- `test_new_class_and_relation`
- `test_new_specialist_term_without_editor_change`
- `test_point_only_configuration`
- `test_policy_change_revision`

**Totale: 261 test in 21 suite.**

## Addendum SE-06B — validatore specialistico

La revisione di `specialist.py` applica le convenzioni di DDTA_SOFTWARE_DEVELOPMENT.md §3: tipi dei contenitori, docstring Google-style e riferimenti SEC-EXT. Non modifica gli algoritmi o le regole ontologiche. Il confronto AST, al netto di docstring, annotazioni e raggruppamento degli import, non ha rilevato variazioni.

| Regola | Nuove prove in `test_se06b.py` |
| --- | --- |
| SEC-EXT-01 | `test_effect_identity`, `test_effect_fields` |
| SEC-EXT-02 | `test_goal_cardinality` |
| SEC-EXT-03 | `test_target_cardinality`, `test_input_only_target`, `test_ambiguous_and_cyclic_target`, `test_inherited_references_and_inverse` |
| SEC-EXT-04 | `test_function_type_and_effect` |
| SEC-EXT-05 | `test_inverse`, `test_inherited_references_and_inverse` |

Le nove prove sono state eseguite localmente con successo, usando la fixture specialistica indipendente da CRYPTOGRAPHY e la pipeline di preparazione esistente. Totale cumulativo atteso: 270 test in 22 suite. La regressione cumulativa e la revisione architetturale completa non sono ancora attestate da questo addendum.

## Addendum SE-06B.3 — revisione architetturale

La regressione Windows SE-06B ha attestato 270/270 test in 22 suite (prima del delta B.3). La revisione dei 15 moduli SECURITY, i risultati dell’ispezione delle dipendenze e le correzioni documentali sono riportati in [DDTA_SECURITY_ENGINE_ARCHITECTURE_REVIEW.md](DDTA_SECURITY_ENGINE_ARCHITECTURE_REVIEW.md). Dopo le correzioni, cinque suite locali hanno superato 79/79 test; la nuova regressione cumulativa resta da eseguire. Le difformità SQ-SEC-01–07 sono registrate senza introdurre nuove funzionalità.

### Aggiornamento SE-06C3B — SEC-R5 / SE-L07 / SE-L10 / INT-API-05

La provenienza esplicita di una rimozione è obbligatoria ai confini operativi: firma `inverse-removal`, schema regola e schema payload. `validate_payload` non accetta più il caso storico privo di origine. `test_se06c3b.py::test_rule_requires_origin`, `test_resolver_requires_origin`, `test_payload_requires_origin`, `test_payload_origin_type`, `test_payload_origin_consistency`, `test_real_producer`, `test_published_example` verificano omissione, tipo, coerenza e produttore effettivo. Sette prove superate localmente. Restano validi i limiti semantici SEC-R5 della matrice: non si deducono trasformazioni arbitrarie, completamenti runtime o origini ambigue. La qualificazione cumulativa successiva al delta non è ancora eseguita.

### Aggiornamento SE-07A — integrazione del worker globale

SEC-W-01–06 collegano `ddta_security.adapter.SecurityAdapter`, `semantics.restore_semantics` e il manifest `server/engines.json` a `test_se07a.py` e alle tre guide del worker. Registrazione, equivalenza nativa con requisiti espliciti e SEC-POL, cambio delle politiche, indipendenza della classificazione, integrità e riuso della cattura normativa, rifiuto delle opzioni, isolamento dei componenti e requisiti senza catalogo Patterns verificati con dieci prove locali. INT-API-03/04, VS-MOD e KC-07/08: nessuna modifica al protocollo o al coordinatore. SEC-POL-05 ora verificato anche attraverso il worker globale. Non equivale a prova end-to-end del publisher LSP con il worker o del client grafico. Restano da integrare l'analisi dei percorsi nel profilo e il ciclo editoriale completo.

### Aggiornamento SE-07B — selezione PROCESS nel worker

SEC-W-07/08: `adapter.py` delega a `analyze_paths` con valutazione abilitata quando `processIri` è dichiarato; il profilo globale resta invariato. Sei prove in `test_se07b.py` verificano il trasporto nativo completo, separazione dei rami e scope diagnostici, prefissi incompleti, selettori invalidi, severità indipendente e buffer/snapshot. I test SE-07A sono stati confermati 10/10 nella regressione Windows precedente al delta. Nessuna modifica alle regole di sicurezza o al protocollo. Pubblicazione automatica LSP e client GUI ancora da verificare.

### Aggiornamento SE-07C1 — controllo generico della sessione

SE-07B confermato su Windows: 308/308 in 26 suite. VS-MOD-04 e INT-API-04:
il comando Contracts è sostituito dalle operazioni LSP generiche `listEngines`
e `setEngineEnabled`; il coordinatore, protocollo worker, registro e motori
rimangono invariati. `test_se07c1.py` verifica scoperta da registro e profilo,
validazione, opzioni e timeout conservati, attivazione esplicita di un motore
assente dal profilo, pubblicazione e rimozione selettiva delle diagnostiche
SECURITY e di un peer registrato, scarto di un risultato reale riproposto a
una generazione superata. Tre prove locali passate. `test_lsp.py` aggiornato:
quattro prove locali passate, inclusa sessione stdio Contracts. Il test di
integrazione SECURITY esercita `Server.handle` e `Server.tick` senza client
stdio. Non certifica ancora le modifiche di buffer SECURITY via stdio o la GUI.


### SE-07 FINAL — collaudo accorpato

SE-07C1: 311/311 test, 27 suite, due regressioni Windows confermate dal log.
`test_se07_final.py::test_automatic_stdio` (VS-RC-02, VS-MOD-04, VS-LOC,
SEC-W-04) esercita il protocollo reale e i worker SECURITY e Vocabulary.
La pubblicazione del finding Vocabulary nella nuova versione distingue la
conclusione dell'analisi dalla semplice invalidazione immediata. Un report
esplicito successivo conferma i goal covered e il worker completed. Verifica
correzione/ricomparsa, range esatto, attivazione dinamica e file invariati.
Prova locale finale: 1/1, 40,362 s. Nessuna modifica operativa.

`test_five_engine_profile` (INT-API-03/04, SH-INT-03/07): profilo comune con
cinque adattatori, report prima e dopo conoscenza SECURITY invalida. Localmente
Contracts, Vocabulary, Patterns e SECURITY completano il primo run; il secondo
mantiene i tre peer completati con risultati invariati (esclusa revisione
normativa), SECURITY incomplete. SHACL incomplete per pyshacl mancante.
Il test termina deliberatamente con errore di verifica incompleta in tale
ambiente; non è uno skip conteggiabile come pass. Con pyshacl presente si
richiedono cinque completed iniziali, solo SECURITY incomplete dopo l'errore,
report SHACL non conforme con proiezione completa e almeno un finding.
Le shape sono la fixture demo già esistente, non una qualificazione normativa.
Il lanciatore riusa la regressione nativa e il build TypeScript; GUI da verificare
con il server Turtle autonomo dichiarato in editor-dependencies.json.
