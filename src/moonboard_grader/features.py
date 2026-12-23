"""Numbers that describe a problem, using only what is known before anyone climbs it."""

import math
from collections.abc import Mapping

from moonboard_grader.data import Hold, Problem


def all_holds(problem: Problem) -> tuple[Hold, ...]:
    return problem.start + problem.mid + problem.end


def hold_count(problem: Problem) -> int:
    return len(all_holds(problem))


def mean_hold_score(problem: Problem, scores: Mapping[Hold, int]) -> float:
    """Average hold quality. Higher means better holds, so usually an easier problem."""
    holds = all_holds(problem)
    return sum(scores[hold] for hold in holds) / len(holds)


def largest_gap(problem: Problem) -> float:
    """Longest distance, in grid squares, from any hold to the nearest hold below it.

    A rough stand-in for the biggest move. It ignores the actual sequence of moves, which the data
    does not contain.
    """
    holds = all_holds(problem)
    return max(
        min(math.dist(hold, lower) for lower in holds if lower[1] < hold[1])
        for hold in holds
        if any(lower[1] < hold[1] for lower in holds)
    )
