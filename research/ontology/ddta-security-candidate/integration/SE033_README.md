# SE-03.3 — servizio PROCESS indipendente

Baseline: SE032B_R1. Overlay aggiuntivo: tools/common/ddta_process_paths e tools/common/docs/DDTA_PROCESS_PATHS.md. Nessuna modifica alle ontologie, ai motori esistenti o al protocollo. Preparare il workspace con integration/prepare.py come nelle revisioni precedenti.

Eseguire `python integration/test_se033.py`. Le suite precedenti restano disponibili. Consultare verification/SE033_*.log per i risultati. La suite stage041 è rimasta incompleta per timeout in questa sessione; non è inclusa nei risultati positivi. SE-03.4 deve ancora collegare i percorsi all'interprete lineare, conservando identità, condizioni e scope. Parallelismo, cicli, invocazioni e valutazione delle condizioni non implementati.
