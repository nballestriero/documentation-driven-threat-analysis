"""Independent engine execution and versioned analysis profiles.

References: VS-MOD-01–03, VS-CTX-02, VS-RPT-01/04.
"""
from dataclasses import dataclass, field
from pathlib import Path
from time import monotonic
from hashlib import sha256
import json
import os
import subprocess
import sys

import yaml

from .context import AnalysisContext, ContextResolver
from .engine_results import project_findings
from ddta_engine.protocol import decode_json, validate
from .worker_protocol import encode_request


@dataclass(frozen=True)
class EngineSpec:
    """Import target and required coverage, without importing the engine."""

    module: str
    requires_full_model: bool = True
    import_roots: tuple[Path, ...] = ()
    requires_fresh_catalog: bool = False
    required_knowledge: tuple[str, ...] = ()


def load_registry(path: Path) -> dict[str, EngineSpec]:
    """Read a trusted local manifest, independent of engine implementation."""
    data = decode_json(path.read_text(encoding="utf-8"))
    validate("manifest", data)
    registry = {}
    for name, entry in data["engines"].items():
        roots = tuple((path.parent / item).resolve()
                      for item in entry.get("importRoots", []))
        registry[name] = EngineSpec(entry["module"],
                                    entry.get("requiresFullModel", True), roots,
                                    entry.get("requiresFreshCatalog", False),
                                    tuple(entry.get("requiredKnowledge", [])))
    return registry


@dataclass(frozen=True)
class EngineRequest:
    """One engine's configured options and execution limit in seconds."""

    id: str
    enabled: bool = True
    timeout: float = 30.0
    options: dict = field(default_factory=dict)


def load_profile(path: Path) -> tuple[EngineRequest, ...]:
    """Read the explicit complete-analysis profile; reject ambiguous entries.

    Raises:
        ValueError: Invalid profile structure, duplicate ID or timeout.
        OSError: Profile cannot be read.
    """
    data = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or set(data) != {"engines"}:
        raise ValueError("Expected engines list")
    entries = data["engines"]
    if not isinstance(entries, list):
        raise ValueError("Expected engines list")
    requests = []
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) - {"id", "enabled", "timeout", "options"}:
            raise ValueError("Invalid engine entry")
        name = entry.get("id")
        enabled = entry.get("enabled", True)
        timeout = entry.get("timeout", 30)
        options = entry.get("options", {})
        if (not isinstance(name, str) or not name.strip() or name in seen
                or type(enabled) is not bool or type(timeout) not in (int, float)
                or not 0 < timeout <= 3600 or not isinstance(options, dict)):
            raise ValueError("Invalid engine ID, configuration or timeout")
        json.dumps(options, allow_nan=False)
        seen.add(name)
        requests.append(EngineRequest(name, enabled, timeout, options))
    return tuple(requests)


class EngineManager:
    """Run registered engines independently using independent Python subprocesses.

    Notes:
        This synchronous API is intended for a background analysis coordinator.
        It does not publish editor diagnostics or maintain an editor cache.
    """

    def __init__(self, registry: dict[str, EngineSpec] | None = None,
                 *, framework_root: Path | None = None,
                 manifest: Path | None = None) -> None:
        """Configure the worker coordinator from an explicit engine registry.

        Args:
            registry: Injected engine specifications, or None to load a manifest.
            framework_root: Framework used to locate engine dependencies.
            manifest: Explicit manifest path, overriding the bundled location.
        Notes:
            INT-API-04: the registry is copied; engine recognition logic
            remains in the registered workers, not in this coordinator.
        """
        self.framework_root = (framework_root.resolve() if framework_root is not None
                               else Path(__file__).resolve().parents[4])
        manifest_path = (manifest or self.framework_root / "tools" /
                         "vscode-tool" / "server" / "engines.json")
        self.registry = dict(registry if registry is not None else
                             load_registry(manifest_path))

    def run(self, context: AnalysisContext, request: EngineRequest) -> dict:
        """Return a status and original result without suppressing failures."""
        spec = self.registry.get(request.id)
        if not request.enabled:
            return {"status": "disabled"}
        if spec is None:
            return {"status": "unavailable"}
        missing = [str(root) for root in spec.import_roots if not root.is_dir()]
        if missing:
            return {"status": "unavailable",
                    "error": "Missing engine import roots: " + ", ".join(missing)}
        if not context.snapshot.complete or (spec.requires_full_model and not context.full_model):
            return {"status": "incomplete"}
        if context.knowledge is None or context.knowledge_error is not None:
            return {"status": "incomplete", "error": context.knowledge_error
                    or "No valid knowledge context"}
        if spec.requires_fresh_catalog and context.catalog_dirty:
            return {"status": "incomplete", "error":
                    "Available vocabulary catalog changed; reload knowledge"}
        for name in spec.required_knowledge:
            error = context.knowledge.component_error(name)
            if error is not None:
                return {"status": "incomplete", "error": error}
        response = self._run_worker(spec, context, request)
        if response["status"] == "completed":
            try:
                envelope = response.get("result")
                response["findings"] = project_findings(envelope)
                response["result"] = envelope["payload"]
                response["protocolVersion"] = envelope["protocolVersion"]
            except ValueError as exc:
                # Preserve native output for investigation; do not certify
                # a malformed diagnostic transport as a successful analysis.
                response["status"] = "failed"
                response["error"] = str(exc)
        return response

    def _worker_environment(self, spec: EngineSpec) -> dict[str, str]:
        """Return explicit import paths for the independent Python worker.

        Notes:
            Changes to sys.path in the server do not propagate to subprocesses.
            The configured framework takes precedence over inherited paths.
            No engine is imported while preparing its environment.
        References:
            VS-MOD-03, VS-RC-01.
        """
        env = os.environ.copy()
        paths = [str(Path(__file__).resolve().parents[1]),
                 str(self.framework_root / "tools" / "common"),
                 str(self.framework_root / "tools" / "diagnostic-tool"),
                 str(self.framework_root / "tools" / "vocabulary-tool")]
        paths.extend(str(root) for root in spec.import_roots)
        paths.extend(p for p in env.get("PYTHONPATH", "").split(os.pathsep) if p)
        env["PYTHONPATH"] = os.pathsep.join(dict.fromkeys(paths))
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return env

    def _run_worker(self, spec: EngineSpec, context: AnalysisContext,
                    request: EngineRequest) -> dict:
        """Bound worker execution and clean up after success, timeout or crash."""
        try:
            # Standard subprocess pipes avoid multiprocessing's Windows
            # DuplicateHandle handshake, including when called from LSP threads.
            completed = subprocess.run(
                [sys.executable, "-B", "-m", "ddta_workspace.engine_worker"],
                input=encode_request(spec.module, context, request.options),
                capture_output=True, timeout=request.timeout, check=False,
                env=self._worker_environment(spec),
            )
            if completed.returncode != 0:
                return {"status": "failed", "error":
                        completed.stderr.decode("utf-8", errors="replace").strip()
                        or f"Worker exited with code {completed.returncode}"}
            result = decode_json(completed.stdout)
            if not isinstance(result, dict) or result.get("status") not in {
                    "completed", "failed"}:
                raise ValueError("Invalid worker response")
            return result
        except subprocess.TimeoutExpired:
            # subprocess.run kills and waits for the child before raising.
            return {"status": "timeout"}
        except (OSError, ValueError, RuntimeError) as exc:
            return {"status": "failed", "error": str(exc) or "Worker exited without result"}

    def analyze(self, resolver: ContextResolver,
                requests: tuple[EngineRequest, ...], scope: str = "project",
                path: Path | None = None) -> dict:
        """Execute a profile on a single snapshot, retaining every status.

        Notes:
            Global scope is the conservative default for Contracts. A partial
            context is never silently presented as a global comparison.
        """
        context = resolver.resolve(scope, path)
        start = monotonic()
        engines = []
        for request in requests:
            result = self.run(context, request)
            engines.append({"id": request.id, "enabled": request.enabled,
                            "options": request.options, "timeout": request.timeout,
                            **result})
        return {"project": resolver.index.config.project,
                "revision": context.snapshot.revision, "scope": scope,
                "knowledgeRevision": context.knowledge.revision if context.knowledge else None,
                "knowledgeError": context.knowledge_error,
                "catalogDirty": context.catalog_dirty,
                "knowledgeComponents": {item.name: item.error
                    for item in context.knowledge.artifacts} if context.knowledge else {},
                "activeModules": list(context.knowledge.active_modules) if context.knowledge else [],
                "fullModel": context.full_model,
                "parseComplete": context.snapshot.complete,
                "documents": [{"path": str(d.path), "role": d.role,
                               "version": d.version, "error": d.error,
                               "sha256": sha256(d.text.encode("utf-8")).hexdigest()}
                              for d in context.snapshot.documents],
                "engines": engines, "elapsedSeconds": monotonic() - start}
