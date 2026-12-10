"""Prepare the integrated authoring example outside the framework (VS-PROJ-02)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]


def prepare(destination: Path, framework: Path = ROOT) -> Path:
    """Generate active OWL and copy current example sources into a new workspace.

    Args:
        destination: New project directory outside the framework.
        framework: Current standalone DDTA distribution.
    Returns:
        Absolute path to the prepared project.
    Raises:
        ValueError: Destination already exists or overlaps the framework.
        subprocess.CalledProcessError: Ontology generation failed.
    """
    destination = destination.resolve()
    framework = framework.resolve()
    if destination.exists() or destination.is_relative_to(framework):
        raise ValueError("Use a new project directory outside the framework")
    ontology = framework / "ontologies"
    core = ontology / "core/DDTA_CORE.md"
    crypto = ontology / "cryptography/DDTA_CRYPTOGRAPHY.md"
    contracts = crypto.with_name("DDTA_CRYPTOGRAPHY_CONTRACTS.md")
    destination.mkdir(parents=True)
    subprocess.run([sys.executable, "-B", str(framework / "tools/ontology-tool/ontology_from_md.py"),
                    "--source", str(core), "--source", str(crypto), "--source", str(contracts),
                    "--generate", "--output-dir", str(destination / "owl")], check=True)
    normative = destination / "normative"
    normative.mkdir()
    shutil.copyfile(core, normative / core.name)
    shutil.copytree(ontology / "patterns", normative / "patterns")
    specialized = normative / "crypto"
    specialized.mkdir()
    shutil.copyfile(crypto.with_name("DDTA_CRYPTOGRAPHY_PATTERNS.md"),
                    specialized / "DDTA_CRYPTOGRAPHY_PATTERNS.md")
    shutil.copytree(crypto.parent / "patterns", specialized / "patterns")
    model = destination / "model"
    model.mkdir()
    text = (framework / "examples/patterns/transmission/04_INFERRED.ttl").read_text(encoding="utf-8")
    # The same RDF graph is deliberately divided into two source formats.
    marker = "\n@prefix ddta:"
    first, separator, last = text.partition(marker)
    if not separator:
        raise ValueError("Expected the two sections of the transmission example")
    (model / "transmission.ttl").write_text(first + "\n", encoding="utf-8")
    (model / "characterization.md").write_text(
        "# Caratterizzazione specialistica\n\n```turtle\n" + separator.lstrip("\n") + last.rstrip() + "\n```\n",
        encoding="utf-8")
    shutil.copyfile(framework / "examples/cryptography/REFERENCE_CONTRACT_EXAMPLE.ttl",
                    model / "contracts.ttl")
    (model / "probe.ttl").write_text(
        "@prefix d: <https://w3id.org/ddta/core#> .\n"
        "@prefix ex: <urn:ddta:authoring:> .\n\n"
        "ex:Probe a d:Function ; d:hasOutputContract ex:Output .\n"
        "ex:Output a d:Contract ; d:hasContractElement ex:Element .\n"
        "ex:Element a d:ContractElement ; d:minOccurs 1 ; d:maxOccurs 1 .\n", encoding="utf-8")
    config = {
        "project": "ddta-authoring", "frameworkRoot": str(framework),
        "model": ["model/*.ttl", "model/*.md"], "knowledge": [],
        "ontologyModules": {"core": "owl/core.ttl", "cryptography": "owl/cryptography.ttl"},
        "activeModules": ["core", "cryptography"],
        "shacl": {"mode": "candidate", "generate": True,
                  "moduleSources": {"core": ["normative/DDTA_CORE.md"]}},
        "patterns": {"experimental": True, "moduleSources": {
            "core": ["normative/patterns/DDTA_COMMUNICATION_PATTERNS.md"],
            "cryptography": ["normative/crypto/DDTA_CRYPTOGRAPHY_PATTERNS.md"]}},
    }
    profile = {"engines": [
        {"id": "contracts", "enabled": True, "timeout": 60, "options": {"mode": "explore"}},
        {"id": "vocabulary", "enabled": True, "timeout": 60, "options": {
            "controlledNamespaces": ["https://w3id.org/ddta/core#", "https://w3id.org/ddta/cryptography#"]}},
        {"id": "shacl", "enabled": True, "timeout": 120, "options": {"language": "it"}},
        {"id": "patterns", "enabled": True, "timeout": 60, "options": {"inference": "rdfs-chain"}},
    ]}
    for name, value in (("ddta-project.yaml", config), ("analysis-profile.yaml", profile)):
        (destination / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    shutil.copyfile(Path(__file__).with_name("README.md"), destination / "README.md")
    return destination


def main() -> None:
    """Prepare a new disposable project; never write into the source distribution."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(prepare(args.destination))


if __name__ == "__main__":
    main()
