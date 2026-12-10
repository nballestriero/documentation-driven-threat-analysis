"""Independent worker for isolation tests, not a production engine."""
import os
import time

from ddta_workspace.context import AnalysisContext


def analyze(context: AnalysisContext, options: dict) -> dict:
    """Simulate success, failure, abrupt exit or timeout."""
    action = options.get("action")
    if action == "fail":
        raise ValueError("fixture failure")
    if action == "exit":
        os._exit(7)
    if action == "sleep":
        time.sleep(10)
    print("fixture console output")
    return {"protocolVersion": 1, "findings": [],
            "payload": {"revision": context.snapshot.revision}}
