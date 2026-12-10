"""Local subprocess entry point for registered adapters (VS-MOD-01–03)."""
from contextlib import redirect_stdout
from importlib import import_module
import json
import sys

from .worker_protocol import decode_request
from ddta_engine.protocol import validate_result


def main() -> None:
    """Read one private request and write one JSON response before exiting.

    Notes:
        The parent selects the trusted module. This is not a network service
        or a security sandbox. Adapter console output goes to stderr, not
        the structured response channel or the LSP stdout stream.
    """
    result = None
    try:
        module, context, options = decode_request(sys.stdin.buffer.read())
        with redirect_stdout(sys.stderr):
            result = import_module(module).analyze(context, options)
            validate_result(result)
        response = json.dumps({"status": "completed", "result": result},
                              allow_nan=False)
    except Exception as exc:
        failure = {"status": "failed", "error": str(exc)}
        if result is not None:
            try:
                json.dumps(result, allow_nan=False)
                failure["result"] = result
            except (TypeError, ValueError):
                pass
        response = json.dumps(failure, allow_nan=False)
    sys.stdout.buffer.write(response.encode("utf-8"))
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
