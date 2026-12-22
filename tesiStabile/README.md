# DDTA — Framework

Documentation-Driven Threat Analysis (DDTA): specifiche normative, strumenti e esempi correnti. Lo stato di approvazione delle singole dichiarazioni è indicato nelle schede normative; l'inclusione di un esempio non promuove automaticamente una proposta.

- [Introduzione al framework DDTA](DDTA_INTRODUCTION.md)
- [Standard editoriale della documentazione](DDTA_EDITORIAL_STANDARD.md)
- [Guida di documentazione ed estensione delle ontologie](DDTA_DOCUMENTATION_GUIDE.md)
- [Metodo di organizzazione della documentazione progettuale](tools/documentation-tool/docs/DDTA_DOCUMENTATION.md) e [percorso applicativo Plate Gate](examples/plate-gate/diario/DDTA_DIARIO_DI_BORDO_PLATE_GATE.md)
- [Architettura di validazione](tools/DDTA_VALIDATION_ARCHITECTURE.md)
- [Sviluppo software](tools/DDTA_SOFTWARE_DEVELOPMENT.md)
- [Servizi comuni](tools/common/docs/DDTA_COMMON_SERVICES.md) e [sviluppo dei motori](tools/common/docs/DDTA_ENGINE_DEVELOPMENT.md)
- [CORE](ontologies/core/DDTA_CORE.md), [PROCESS](ontologies/process/DDTA_PROCESS.md), [DATA](ontologies/data/DDTA_DATA.md), [CRYPTOGRAPHY](ontologies/cryptography/DDTA_CRYPTOGRAPHY.md), [SECURITY](ontologies/security/DDTA_SECURITY_METHODOLOGY.md) e [Patterns](ontologies/patterns/DDTA_PATTERNS.md)
- [VS Code](tools/vscode-tool/README.md) e [visualizzazione](tools/visualization-tool/README.md)

## Verifica autonoma

Installare le dipendenze Python con `python -m pip install -r requirements.txt` in un ambiente virtuale. Eseguire `python -B verify_framework.py` dalla radice. Il verificatore avvia le suite in processi distinti, senza richiedere pacchetti incrementali. Non sostituisce il collaudo grafico VS Code né la qualificazione dei singoli cataloghi SHACL. Per la compilazione del client e il server Turtle esterno seguire la guida VS Code.

La verifica comprende anche le suite di integrazione SECURITY. Ogni file di test
SECURITY viene eseguito in un processo Python distinto per isolare gli import
e i workspace modificabili. Le schede candidate vengono utilizzate solo in
copie temporanee esplicite: la verifica non ne modifica lo stato normativo.
Vedere [test SECURITY](tools/security-tool/tests/README.md).
