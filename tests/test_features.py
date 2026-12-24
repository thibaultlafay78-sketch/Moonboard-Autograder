import math

import pytest

from moonboard_grader.data import Problem, load_hand_preferences, load_hold_scores
from moonboard_grader.features import (
    count_crossed_and_open_moves,
    hold_count,
    largest_gap,
    match_aware_reach,
    mean_hold_score,
)


def problem(start, mid, end):
    return Problem("1", tuple(start), tuple(mid), tuple(end), "7A", False, 0)


def test_hold_count_covers_every_role():
    assert hold_count(problem([(0, 4), (1, 4)], [(2, 9)], [(3, 17)])) == 4


def test_largest_gap_is_the_longest_reach_to_the_nearest_lower_hold():
    # (0,4)->(3,8) is a 3-4-5 triangle; (3,8)->(3,17) is 9.
    assert largest_gap(problem([(0, 4)], [(3, 8)], [(3, 17)])) == 9


def test_largest_gap_uses_the_nearest_lower_hold_not_the_previous_one():
    p = problem([(0, 4)], [(10, 9), (0, 10)], [(0, 17)])
    assert largest_gap(p) == pytest.approx(math.hypot(10, 5))


def test_extra_foothold_nearby_does_not_shorten_an_unrelated_reach():
    without = problem([(0, 4)], [(3, 8)], [(3, 17)])
    with_extra = problem([(0, 4)], [(1, 5), (3, 8)], [(3, 17)])
    assert largest_gap(with_extra) == largest_gap(without)


def test_mean_hold_score():
    scores = {(0, 4): 8, (3, 8): 2, (3, 17): 5}
    assert mean_hold_score(problem([(0, 4)], [(3, 8)], [(3, 17)]), scores) == 5


def test_hold_scores_use_the_better_hand(tmp_path):
    left, right = tmp_path / "l.csv", tmp_path / "r.csv"
    left.write_text("X_coord,Y_coord,Difficulties,,\n0,4,3,,\n1,4,9,,\n", encoding="utf-8-sig")
    right.write_text("X_coord,Y_coord,Difficulties\n0,4,7\n1,4,2\n", encoding="utf-8-sig")
    assert load_hold_scores(left, right) == {(0, 4): 7, (1, 4): 9}


# Seen from (0, 10), the nearest lower hold is (0, 7), 3 away, and the second is (0, 4), 6 away.
LADDER = problem([(0, 4)], [(0, 7)], [(0, 10)])


@pytest.mark.parametrize(("launch_score", "expected"), [(9, 3), (5, 4.5), (1, 6)])
def test_match_aware_reach_grows_as_the_launch_hold_gets_worse(launch_score, expected):
    scores = {(0, 4): 9, (0, 7): launch_score, (0, 10): 5}
    assert match_aware_reach(LADDER, scores) == pytest.approx(expected)


def test_match_aware_reach_with_only_one_lower_hold_is_the_plain_distance():
    p = problem([(0, 4)], [], [(3, 8)])
    assert match_aware_reach(p, {(0, 4): 1, (3, 8): 1}) == 5


@pytest.mark.parametrize(
    ("target_column", "preference", "expected"),
    [
        (7, 1, (1, 0)),  # right hand on the launch hold, target to the right: left hand crosses
        (3, 1, (0, 1)),
        (3, -1, (1, 0)),
        (7, -1, (0, 1)),
        (7, 0, (0, 0)),  # suits both hands: cannot tell
        (5, 1, (0, 0)),  # straight up: neither
    ],
)
def test_crossed_and_open_moves(target_column, preference, expected):
    p = problem([(5, 4)], [], [(target_column, 17)])
    preferences = {(5, 4): preference, (target_column, 17): 0}
    assert count_crossed_and_open_moves(p, preferences) == expected


def test_equally_near_launch_holds_are_not_classified():
    # Picking either hold would favour one side of the board.
    p = problem([(4, 4), (6, 4)], [], [(5, 17)])
    preferences = {(4, 4): 1, (6, 4): 1, (5, 17): 0}
    assert count_crossed_and_open_moves(p, preferences) == (0, 0)


def test_hand_preferences_give_the_better_hand(tmp_path):
    left, right = tmp_path / "l.csv", tmp_path / "r.csv"
    header = "X_coord,Y_coord,Difficulties\n"
    left.write_text(header + "0,4,3\n1,4,9\n2,4,5\n", encoding="utf-8-sig")
    right.write_text(header + "0,4,7\n1,4,2\n2,4,5\n", encoding="utf-8-sig")
    assert load_hand_preferences(left, right) == {(0, 4): 1, (1, 4): -1, (2, 4): 0}
