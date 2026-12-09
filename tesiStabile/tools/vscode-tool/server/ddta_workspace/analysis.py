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
from .workspace import Snapshot
from .worker_protocol import encode_request


@dataclass(frozen=True)
class EngineSpec:
    """Import target and required coverage, without importing the engine."""

    module: str
    requires_full_model: bool = True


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
                 *, framework_root: Path | None = None) -> None:
        self.framework_root = framework_root
        self.registry = dict(registry if registry is not None else {
            "contracts": EngineSpec("ddta_workspace.contracts_adapter")})

    def run(self, context: AnalysisContext, request: EngineRequest) -> dict:
        """Return a status and original result without suppressing failures."""
        spec = self.registry.get(request.id)
        if not request.enabled:
            return {"status": "disabled"}
        if spec is None:
            return {"status": "unavailable"}
        if not context.snapshot.complete or (spec.requires_full_model and not context.full_model):
            return {"status": "incomplete"}
        return self._run_worker(spec, context.snapshot, request)

    def _worker_environment(self) -> dict[str, str]:
        """Return explicit import paths for the independent Python worker.

        Notes:
            Changes to sys.path in the server do not propagate to subprocesses.
            The configured framework takes precedence over inherited paths.
            No engine is imported while preparing its environment.
        References:
            VS-MOD-03, VS-RC-01.
        """
        env = os.environ.copy()
        paths = [str(Path(__file__).resolve().parents[1])]
        if self.framework_root is not None:
            paths.extend(str(self.framework_root / "tools" / name)
                         for name in ("ontology-tool", "diagnostic-tool"))
        paths.extend(p for p in env.get("PYTHONPATH", "").split(os.pathsep) if p)
        env["PYTHONPATH"] = os.pathsep.join(dict.fromkeys(paths))
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        return env

    def _run_worker(self, spec: EngineSpec, snapshot: Snapshot,
                    request: EngineRequest) -> dict:
        """Bound worker execution and clean up after success, timeout or crash."""
        try:
            # Standard subprocess pipes avoid multiprocessing's Windows
            # DuplicateHandle handshake, including when called from LSP threads.
            completed = subprocess.run(
                [sys.executable, "-B", "-m", "ddta_workspace.engine_worker"],
                input=encode_request(spec.module, snapshot, request.options),
                capture_output=True, timeout=request.timeout, check=False,
                env=self._worker_environment(),
            )
            if completed.returncode != 0:
                return {"status": "failed", "error":
                        completed.stderr.decode("utf-8", errors="replace").strip()
                        or f"Worker exited with code {completed.returncode}"}
            result = json.loads(completed.stdout)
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
                "fullModel": context.full_model,
                "parseComplete": context.snapshot.complete,
                "documents": [{"path": str(d.path), "role": d.role,
                               "version": d.version, "error": d.error,
                               "sha256": sha256(d.text.encode("utf-8")).hexdigest()}
                              for d in context.snapshot.documents],
                "engines": engines, "elapsedSeconds": monotonic() - start}
