"""Convert between Font grades and numbers.

Models need numbers, and the numbers must keep the order of the grades: predicting 7A+ for a 7A
is a smaller mistake than predicting 8A. Treating grades as unrelated categories would lose that.

One step per grade assumes every step is equally large. That is a simplification, but it makes
"off by one grade" easy to measure and explain.
"""

import math

# Font rather than V grades because the source data uses Font, and V grades merge some of them
# (6C and 6C+ are both V5), which would throw information away.
FONT_GRADES: tuple[str, ...] = (
    "6A", "6A+", "6B", "6B+", "6C", "6C+",
    "7A", "7A+", "7B", "7B+", "7C", "7C+",
    "8A", "8A+", "8B", "8B+",
)  # fmt: skip

_INDEX = {grade: i for i, grade in enumerate(FONT_GRADES)}


def grade_to_index(grade: str) -> int:
    """Return the position of a Font grade on the scale."""
    # Fail loudly: a silent default here would become a wrong training label.
    if grade not in _INDEX:
        raise ValueError(f"Unknown grade: {grade!r}")
    return _INDEX[grade]


def index_to_grade(index: float) -> str:
    """Return the grade nearest to a model's output, clamped to the ends of the scale."""
    if not math.isfinite(index):
        raise ValueError(f"Grade index must be finite, got {index}")
    nearest = round(index)
    return FONT_GRADES[max(0, min(nearest, len(FONT_GRADES) - 1))]
