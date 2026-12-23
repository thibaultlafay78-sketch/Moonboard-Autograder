import pytest

from moonboard_grader.grades import FONT_GRADES, grade_to_index, index_to_grade


def test_every_grade_survives_a_round_trip():
    for grade in FONT_GRADES:
        assert index_to_grade(grade_to_index(grade)) == grade


def test_harder_grades_have_higher_numbers():
    # Guards the property the model relies on, especially around "+" and the 6C+/7A boundary.
    ordered = ["6B+", "6C", "6C+", "7A", "7A+", "8B+"]
    indices = [grade_to_index(g) for g in ordered]
    assert indices == sorted(set(indices))


def test_neighbouring_grades_are_one_apart():
    assert grade_to_index("7A") - grade_to_index("6C+") == 1


@pytest.mark.parametrize("bad", ["", "V5", "6b+", "9A", None])
def test_unknown_grade_is_rejected(bad):
    with pytest.raises(ValueError, match="Unknown grade"):
        grade_to_index(bad)


@pytest.mark.parametrize(
    ("prediction", "expected"),
    [(3.4, "6B+"), (3.6, "6C"), (-5.0, FONT_GRADES[0]), (99.0, FONT_GRADES[-1])],
)
def test_model_output_is_rounded_and_clamped(prediction, expected):
    assert index_to_grade(prediction) == expected


def test_nan_prediction_is_rejected():
    with pytest.raises(ValueError, match="finite"):
        index_to_grade(float("nan"))
