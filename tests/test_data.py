import json
import pickle
from pathlib import Path

import pytest

from moonboard_grader.data import (
    Problem,
    clean,
    load_known_holds,
    load_problems,
    load_raw,
    save_problems,
)

KNOWN = {(c, r) for c in range(11) for r in range(1, 18)} - {(0, 5)}


def raw(start=((0, 4),), mid=((3, 8), (4, 12)), end=((5, 17),), **overrides):
    record = {
        "start": [list(h) for h in start],
        "mid": [list(h) for h in mid],
        "end": [list(h) for h in end],
        "grade": "7A",
        "user_grade": "8A",
        "is_benchmark": False,
        "repeats": 3,
        "url": "https://example.com/1/secret-name",
        "setter": {"Firstname": "Jane", "Lastname": "Doe", "City": "Paris"},
    }
    return record | overrides


def reasons(result):
    return {r.id: r.reason for r in result.rejected}


# --- Loading files safely ---


def test_plain_pickle_loads(tmp_path):
    path = tmp_path / "ok"
    path.write_bytes(pickle.dumps({"1": raw()}))
    assert load_raw(path)["1"]["grade"] == "7A"


def test_pickle_that_imports_code_is_blocked(tmp_path):
    path = tmp_path / "bad"
    path.write_bytes(pickle.dumps({"1": Path("x")}))
    with pytest.raises(pickle.UnpicklingError, match="blocked"):
        load_raw(path)


def test_known_holds_are_read_despite_bom_and_blank_columns(tmp_path):
    path = tmp_path / "holds.csv"
    path.write_text("X_coord,Y_coord,Difficulties,,\n0,17,5,,\n3,4,2,,\n", encoding="utf-8-sig")
    assert load_known_holds(path) == {(0, 17), (3, 4)}


# --- What a cleaned problem contains ---


def test_personal_data_and_leaky_fields_are_dropped():
    problem = clean({"1": raw()}, KNOWN).problems[0]
    assert set(vars(problem)) == {"id", "start", "mid", "end", "grade", "is_benchmark", "repeats"}


def test_hold_order_does_not_matter():
    a = clean({"1": raw(mid=[(3, 8), (4, 12)])}, KNOWN).problems[0]
    b = clean({"1": raw(mid=[(4, 12), (3, 8)])}, KNOWN).problems[0]
    assert a == b


# --- Repair ---


def test_problem_saved_several_times_over_is_repaired():
    # Shape of real problem 307837: 8 starts, 16 mids, 4 finishes = one 2+4+1 problem, four times.
    start, mid, end = [(0, 4), (2, 5)], [(1, 7), (3, 9), (4, 11), (5, 14)], [(5, 17)]
    result = clean({"1": raw(start * 4, mid * 4, end * 4)}, KNOWN)
    problem = result.problems[0]
    assert (len(problem.start), len(problem.mid), len(problem.end)) == (2, 4, 1)
    assert result.repaired == ("1",)


# --- Reject ---


@pytest.mark.parametrize(
    ("record", "reason"),
    [
        (raw(start=[(0, 4), (1, 4), (2, 4)]), "start holds"),
        (raw(start=[]), "start holds"),
        (raw(end=[(0, 17), (1, 17), (2, 17)]), "finish holds"),
        (raw(end=[]), "finish holds"),
        (raw(start=[(3, 8)], mid=[(3, 8)]), "several roles"),
        (raw(start=[(0, 5)]), "unknown hold"),
        (raw(grade="V5"), "unknown grade"),
        (raw(end=[(5, 16)]), "top row"),
        (raw(repeats=-1), "repeats"),
    ],
)
def test_impossible_problems_are_rejected_with_a_reason(record, reason):
    result = clean({"1": record}, KNOWN)
    assert result.problems == ()
    assert reason in reasons(result)["1"]


# --- Duplicates ---


def test_benchmark_wins_over_a_more_repeated_copy():
    records = {"1": raw(repeats=900), "2": raw(is_benchmark=True, repeats=5)}
    result = clean(records, KNOWN)
    assert [p.id for p in result.problems] == ["2"]
    assert reasons(result) == {"1": "duplicate of 2"}


def test_otherwise_the_most_repeated_copy_wins():
    result = clean({"1": raw(repeats=2), "2": raw(repeats=50, grade="7B")}, KNOWN)
    assert [(p.id, p.grade) for p in result.problems] == [("2", "7B")]


def test_same_holds_with_different_roles_are_different_problems():
    records = {
        "1": raw(start=[(0, 4)], mid=[(2, 5), (3, 8)]),
        "2": raw(start=[(0, 4), (2, 5)], mid=[(3, 8)]),
    }
    assert len(clean(records, KNOWN).problems) == 2


def test_result_does_not_depend_on_input_order():
    records = {"9": raw(), "10": raw(), "3": raw(start=[(1, 4)])}
    backwards = dict(reversed(records.items()))
    assert clean(records, KNOWN) == clean(backwards, KNOWN)


# --- Saving ---


def test_save_and_load_round_trip(tmp_path):
    problems = clean({"1": raw(), "2": raw(start=[(1, 4)])}, KNOWN).problems
    path = tmp_path / "sub" / "clean.json"
    save_problems(problems, path)
    assert load_problems(path) == problems
    assert isinstance(load_problems(path)[0], Problem)
    assert "Jane" not in path.read_text(encoding="utf-8")
    assert isinstance(json.loads(path.read_text(encoding="utf-8")), list)
