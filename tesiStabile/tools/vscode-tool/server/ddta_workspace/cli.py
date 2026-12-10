"""Run a complete project analysis without requiring an editor."""
import argparse
from pathlib import Path

from .analysis import EngineManager, load_profile
from .context import ContextResolver
from .knowledge import KnowledgeService
from .reports import write_report
from .workspace import ProjectConfig, ProjectIndex


def main() -> int:
    """Load selected sources and profile, then write temporary reports."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile", type=Path)
    args = parser.parse_args()
    config = ProjectConfig.load(args.project)
    index = ProjectIndex(config)
    index.refresh()
    requests = load_profile(args.profile or config.root / "analysis-profile.yaml")
    result = EngineManager(framework_root=config.framework_root).analyze(
        ContextResolver(index, KnowledgeService(config)), requests)
    paths = write_report(result, args.output, (config.root, config.framework_root))
    for path in paths:
        print(path)
    return int(not result["parseComplete"] or any(
        e["status"] not in {"completed", "disabled"} for e in result["engines"]))


if __name__ == "__main__":
    raise SystemExit(main())
