# Consolidamento PROCESS — R1

Baseline candidata: DDTA_SECURITY_ENGINE_SE035D_R1.

Documentazione principale:
- `overlay/tools/common/docs/DDTA_PROCESS_PATHS_CONSOLIDATION.md`: matrice normativa, profilo, API, limiti, utilizzi.
- `overlay/tools/common/docs/DDTA_PROCESS_PATHS.md`: guida del servizio.
- `overlay/DDTA_DOCUMENTATION_GUIDE.md`: inquadramento metodologico.

Codice modificato: `overlay/tools/common/ddta_process_paths/paths.py`.
Nuovi test: `test_process_consolidation.py`. Nessuna modifica alla baseline,
alle ontologie, ai test precedenti, alla semantica specialistica SECURITY o
al protocollo. Le nuove segnalazioni sono limiti del profilo; il motivo
storico cycle-unsupported è mantenuto per compatibilità.

Eseguire da PowerShell, nella radice del pacchetto:

```powershell
python .\integration\test_process_consolidation.py
Get-ChildItem .\integration\test_*.py | Sort-Object Name | ForEach-Object {
    & python $_.FullName
    if ($LASTEXITCODE -ne 0) { throw "Test fallito: $($_.Name)" }
}
```

La prima prova è già compresa nella seconda procedura (14 suite, 172 prove).
I log della verifica locale sono in `verification/PROCESS_CONSOLIDATION_*.log`.
La regressione completa VS Code (`integration/run_regressions.py`) è distinta
ed è rimandata al consolidamento complessivo.
