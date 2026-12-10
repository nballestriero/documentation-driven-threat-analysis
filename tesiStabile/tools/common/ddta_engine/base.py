"""Template Method for Python adapters; the wire contract remains mandatory."""
from abc import ABC, abstractmethod
from typing import Generic, TypeVar, final

from .protocol import validate_result
from .result import EngineOutput, EngineResult

ContextT = TypeVar("ContextT")


class DDTAEngine(ABC, Generic[ContextT]):
    """Shared execution template; no imports from individual engines or VS Code."""

    @final
    def run(self, context: ContextT, options: dict) -> EngineResult:
        """Invoke the specialist hook and validate its common result.

        Args:
            context: Already decoded context supplied by the worker.
            options: Engine-specific JSON options.

        Returns:
            Validated versioned result envelope.

        Raises:
            ValueError: Invalid result. Specialist exceptions propagate.

        Notes:
            Request validation and decoding belong to the existing worker
            boundary; they are not repeated inside each adapter.
        """
        output = self.analyze(context, options)
        if not isinstance(output, dict) or set(output) != {"findings", "payload"}:
            raise ValueError("Engine hook must return findings and payload")
        result: EngineResult = {"protocolVersion": 1,
                                "findings": output["findings"],
                                "payload": output["payload"]}
        validate_result(result)
        return result

    @abstractmethod
    def analyze(self, context: ContextT, options: dict) -> EngineOutput:
        """Return findings and specialist payload; run attaches protocolVersion."""
        raise NotImplementedError
