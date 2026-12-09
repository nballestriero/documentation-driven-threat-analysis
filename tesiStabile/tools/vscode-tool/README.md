# DDTA — VS Code Tool

Infrastruttura comune di authoring e analisi. Documenti:
[Specifica](docs/DDTA_VSCODE.md), [Utilizzo del nucleo](docs/DDTA_VSCODE_USAGE.md),
[Architettura interna](docs/DDTA_VSCODE_INTERNALS.md).

`server/ddta_workspace` contiene il nucleo indipendente di gestione del progetto.
`tests/` contiene i test; `examples/` gli esempi permanenti. Il client VS Code e il server LSP integrano i servizi di authoring e analisi.
L’analisi esplicita usa l’adattatore Contracts in un processo separato e produce report JSON e Markdown. Le prove modificabili e gli output temporanei restano fuori
dal framework.

Il servizio `editing.py` offre completamento e hover su un vocabolario OWL
selezionato, senza avviare motori o modificare i documenti.
