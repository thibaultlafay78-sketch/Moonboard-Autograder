"""Numbers that describe a problem, using only what is known before anyone climbs it."""

import math
from collections.abc import Mapping

from moonboard_grader.data import Hold, Problem

WORST_SCORE, BEST_SCORE = 1, 9  # Range of the expert hold scores.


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


def match_aware_reach(problem: Problem, scores: Mapping[Hold, int]) -> float:
    """Longest reach, in grid squares, allowing for whether the launch hold can be matched.

    On a good hold both hands fit, so the move starts from the nearest lower hold. On a bad one the
    moving hand is assumed to start from the second nearest. Scores in between blend the two.
    """
    reaches = []
    for hold in all_holds(problem):
        launches = _lower_holds_by_distance(problem, hold)
        if not launches:
            continue
        nearest, launch = launches[0]
        second = launches[1][0] if len(launches) > 1 else nearest
        unmatchable = (BEST_SCORE - scores[launch]) / (BEST_SCORE - WORST_SCORE)
        reaches.append(nearest + unmatchable * (second - nearest))
    return max(reaches)


def count_crossed_and_open_moves(
    problem: Problem, preferences: Mapping[Hold, int]
) -> tuple[int, int]:
    """Guess how many moves cross the arms, and how many open them.

    Experimental: the data does not say which hand goes where. We assume the launch hold is held by
    the hand it suits better, so moving towards that hand's side means the other arm crosses over.
    Moves we cannot tell apart are left out of both counts.
    """
    crossed = opened = 0
    for hold in all_holds(problem):
        launches = _lower_holds_by_distance(problem, hold)
        # On a tie, picking either launch hold would favour one side of the board.
        if not launches or (len(launches) > 1 and launches[0][0] == launches[1][0]):
            continue
        launch = launches[0][1]
        direction = (hold[0] - launch[0]) * preferences[launch]
        crossed += direction > 0
        opened += direction < 0
    return crossed, opened


def _lower_holds_by_distance(problem: Problem, hold: Hold) -> list[tuple[float, Hold]]:
    return sorted(
        (math.dist(hold, lower), lower) for lower in all_holds(problem) if lower[1] < hold[1]
    )
