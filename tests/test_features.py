import math

import pytest

from moonboard_grader.data import Problem, load_hold_scores
from moonboard_grader.features import hold_count, largest_gap, mean_hold_score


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
