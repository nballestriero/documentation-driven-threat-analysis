"""Render analysis reports from a single structured result."""
import json
from pathlib import Path
from tempfile import mkdtemp


def write_report(result: dict, output_root: Path,
                 protected_roots: tuple[Path, ...]) -> tuple[Path, Path]:
    """Write JSON and Markdown in a unique directory outside source trees.

    Args:
        result: Structured output of the analysis manager.
        output_root: Existing or designated temporary output directory.
        protected_roots: Project and framework source roots.

    Returns:
        Paths of the JSON and Markdown representations.

    Raises:
        ValueError: Output directory is inside a protected root.

    References:
        VS-PROJ-02, VS-RPT-02, VS-RPT-04.
    """
    root = output_root.resolve()
    if any(root.is_relative_to(p.resolve()) for p in protected_roots):
        raise ValueError("Report output must be outside source trees")
    payload = json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False)
    root.mkdir(parents=True, exist_ok=True)
    directory = Path(mkdtemp(prefix="ddta-report-", dir=root))
    json_path, md_path = directory / "report.json", directory / "report.md"
    json_path.write_text(payload + "\n", encoding="utf-8")
    lines = ["# DDTA — Project Analysis Report", "",
             f"- Project: {result['project']}", f"- Revision: {result['revision']}",
             f"- Knowledge revision: {result.get('knowledgeRevision')}",
             f"- Active ontology modules: {', '.join(result.get('activeModules', []))}",
             f"- Knowledge error: {result.get('knowledgeError') or 'None'}",
             f"- Obsolete manual result: {result.get('obsolete', False)}",
             f"- Scope: {result['scope']}", f"- Full model: {result['fullModel']}",
             f"- Parse complete: {result['parseComplete']}", "",
             "[Structured result](report.json)", "", "## Engines", ""]
    for engine in result["engines"]:
        lines.extend([f"### {engine['id']} — {engine['status']}", ""])
        if "error" in engine:
            lines.extend([str(engine["error"]), ""])
        if "result" in engine:
            lines.extend(["```json", json.dumps(engine["result"], indent=2,
                                                  ensure_ascii=False), "```", ""])
        if engine.get("status") == "completed" and not engine.get("findings"):
            message = "No diagnostics returned by the selected engine."
            lines.extend([message, ""])
        for record in engine.get("findings", []):
            finding = record["diagnostic"]
            if record.get("contextResource"):
                lines.extend([f"#### {record['contextResource']}", ""])
            lines.extend([f"- **{finding.get('severity')}** `{finding.get('code')}`",
                          "", "    " + json.dumps(finding, ensure_ascii=False), ""])
    lines.extend(["## Source documents", ""])
    for doc in result["documents"]:
        lines.append(f"- {doc['role']}: {doc['path']} (version: {doc['version']})"
                     + (f" — parse error: {doc['error']}" if doc['error'] else ""))
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, md_path
