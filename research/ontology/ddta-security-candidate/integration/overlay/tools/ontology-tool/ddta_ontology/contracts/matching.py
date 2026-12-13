"""Bounded exhaustive search of joint, partial injective mappings."""
from dataclasses import dataclass, field

from rdflib.term import Identifier

from .model import ComparisonJob, Mapping, Occurrence, Path
from .structure import ContractGraphs, content_types


@dataclass(frozen=True)
class MatchingProblem:
    """Ordered reference occurrences and structural/semantic candidates."""

    items: list[Occurrence]
    candidates: dict[Occurrence, list[Path]]


def build_problem(graphs: ContractGraphs, group: list[ComparisonJob]) -> MatchingProblem:
    """Build candidates at equal depth, including untyped structural candidates.

    References: RC-MATCH-01, RC-MATCH-03, RC-STRUCT-01.
    """
    items = [(i, path) for i, job in enumerate(group) for path in job.reference_paths]
    candidates = {
        (i, ref): [
            concrete for concrete in group[i].concrete_paths
            if len(concrete) == len(ref) and (
                graphs.compatible(ref[-1], concrete[-1])
                or not content_types(graphs.knowledge, ref[-1])
                or not content_types(graphs.project, concrete[-1])
            )
        ]
        for i, ref in items
    }
    return MatchingProblem(items, candidates)


@dataclass
class _SearchState:
    """Best completed mappings and count of visited search states."""

    best: int = -1
    solutions: list[Mapping] = field(default_factory=list)
    visits: int = 0


def optimal_mappings(
    graphs: ContractGraphs, problem: MatchingProblem, limit: int,
) -> list[Mapping]:
    """Enumerate all maximum-scoring mappings under identity/path constraints.

    Args:
        graphs: Read-only graph view for semantic compatibility checks.
        problem: Ordered reference occurrences and candidate paths.
        limit: Maximum visited recursive search states.

    Returns:
        All equally best completed partial mappings, including unmatched cases.

    Raises:
        OverflowError: Search limit exceeded; no partial optimum is returned.
        RecursionError: Python recursion limit reached.

    References:
        RC-MATCH-04, RC-MATCH-05, RC-IDENT-01, RC-LIMIT-02.
    """
    state = _SearchState()
    typed_weight = len(problem.items) + 1

    def visit(
        index: int, mapping: Mapping,
        identity: dict[Identifier, Identifier],
        reverse: dict[Identifier, Identifier],
        score: int,
    ) -> None:
        """Explore one candidate assignment (RC-MATCH-04, RC-LIMIT-02).

        Args:
            index: Next reference occurrence in the ordered search problem.
            mapping: Partial occurrence mapping on the current search branch.
            identity: Reference-to-concrete resource assignments.
            reverse: Concrete-to-reference resource assignments.
            score: Accumulated weight of matches selected on this branch.
        Raises:
            OverflowError: The configured search-state limit is exceeded.
        Notes:
            Update the shared search state with all optimal solutions. Parent
            paths and both identity maps constrain candidates; a bounded
            search is not treated as an exhaustive result.
        """
        state.visits += 1
        if state.visits > limit:
            raise OverflowError
        if index == len(problem.items):
            if score > state.best:
                state.best = score
                state.solutions = []
            if score == state.best:
                state.solutions.append(dict(mapping))
            return
        job_index, reference = problem.items[index]
        key = (job_index, reference)
        for concrete in problem.candidates[key]:
            # RC-STRUCT-01: an occurrence must match beneath its matched parent.
            if len(reference) > 1 and mapping.get((job_index, reference[:-1])) != concrete[:-1]:
                continue
            # RC-IDENT-01: a shared identity must be mapped consistently.
            if (
                reference[-1] in identity and identity[reference[-1]] != concrete[-1]
                or concrete[-1] in reverse and reverse[concrete[-1]] != reference[-1]
            ):
                continue
            if any(j == job_index and value == concrete for (j, _), value in mapping.items()):
                continue
            mapping[key] = concrete
            # RC-MATCH-04: one semantic match outweighs all untyped matches.
            weight = typed_weight if graphs.compatible(reference[-1], concrete[-1]) else 1
            visit(
                index + 1, mapping,
                {**identity, reference[-1]: concrete[-1]},
                {**reverse, concrete[-1]: reference[-1]}, score + weight,
            )
            del mapping[key]
        visit(index + 1, mapping, identity, reverse, score)

    visit(0, {}, {}, {}, 0)
    return state.solutions
