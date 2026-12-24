"""Load the raw MoonBoard scrape and turn it into clean problems.

Order matters: repair, then reject, then remove duplicates. Some valid problems were saved with
every hold repeated, so counting holds before the repair would reject good data.
"""

import csv
import json
import pickle
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from moonboard_grader.grades import FONT_GRADES

Hold = tuple[int, int]  # (column, row): column 0 is A, row 17 is the top row (labelled 18)

TOP_ROW = 17
MAX_START_HOLDS = 2
MAX_FINISH_HOLDS = 2


@dataclass(frozen=True)
class Problem:
    """A valid problem. Setter details and user grades are left out on purpose."""

    id: str
    start: tuple[Hold, ...]
    mid: tuple[Hold, ...]
    end: tuple[Hold, ...]
    grade: str
    is_benchmark: bool
    repeats: int

    @property
    def layout(self) -> tuple[tuple[Hold, ...], ...]:
        return (self.start, self.mid, self.end)


@dataclass(frozen=True)
class Rejection:
    id: str
    reason: str


@dataclass(frozen=True)
class CleaningResult:
    problems: tuple[Problem, ...]
    rejected: tuple[Rejection, ...]
    repaired: tuple[str, ...]


class _PlainDataUnpickler(pickle.Unpickler):
    """Pickles can run code when loaded; blocking every import removes that ability."""

    def find_class(self, module: str, name: str) -> Any:
        raise pickle.UnpicklingError(f"blocked import of {module}.{name}")


def load_raw(path: Path) -> dict[str, dict[str, Any]]:
    with path.open("rb") as file:
        return _PlainDataUnpickler(file).load()


def load_known_holds(path: Path) -> set[Hold]:
    """Read which positions have a hold, from the expert hold scores."""
    return set(_read_scores(path))


def load_hold_scores(left_hand: Path, right_hand: Path) -> dict[Hold, int]:
    """Read how good each hold is, taking whichever hand suits it better.

    Higher means a BETTER hold, although the source column is called "Difficulties".
    """
    left, right = _read_scores(left_hand), _read_scores(right_hand)
    return {hold: max(left[hold], right[hold]) for hold in left}


def load_hand_preferences(left_hand: Path, right_hand: Path) -> dict[Hold, int]:
    """Read which hand each hold suits better: 1 right, -1 left, 0 both equally."""
    left, right = _read_scores(left_hand), _read_scores(right_hand)
    return {hold: (right[hold] > left[hold]) - (right[hold] < left[hold]) for hold in left}


def _read_scores(path: Path) -> dict[Hold, int]:
    # utf-8-sig: the file starts with an invisible marker that would corrupt the first column name.
    with path.open(encoding="utf-8-sig", newline="") as file:
        return {
            (int(row["X_coord"]), int(row["Y_coord"])): int(row["Difficulties"])
            for row in csv.DictReader(file)
        }


def clean(records: Mapping[str, Mapping[str, Any]], known_holds: set[Hold]) -> CleaningResult:
    """Repair what is safely repairable, reject the rest, and keep one copy of each layout."""
    valid: list[Problem] = []
    rejected: list[Rejection] = []
    repaired: list[str] = []

    for id_ in sorted(records, key=int):
        record = records[id_]
        problem = _to_problem(id_, record)
        reason = _find_fault(problem, known_holds)
        if reason:
            rejected.append(Rejection(id_, reason))
            continue
        valid.append(problem)
        if any(len(getattr(problem, role)) < len(record[role]) for role in ("start", "mid", "end")):
            repaired.append(id_)

    kept, duplicates = _drop_duplicates(valid)
    return CleaningResult(tuple(kept), tuple(rejected + duplicates), tuple(repaired))


def _to_problem(id_: str, record: Mapping[str, Any]) -> Problem:
    return Problem(
        id=id_,
        start=_unique_holds(record["start"]),
        mid=_unique_holds(record["mid"]),
        end=_unique_holds(record["end"]),
        grade=record["grade"],
        is_benchmark=record["is_benchmark"],
        repeats=record["repeats"],
    )


def _unique_holds(holds: Iterable[Iterable[int]]) -> tuple[Hold, ...]:
    # Sorted so that two identical problems compare equal whatever order they were saved in.
    return tuple(sorted({(column, row) for column, row in holds}))


def _find_fault(problem: Problem, known_holds: set[Hold]) -> str | None:
    """Return why a problem is impossible, or None if it is fine."""
    holds = problem.start + problem.mid + problem.end
    if not 1 <= len(problem.start) <= MAX_START_HOLDS:
        return f"{len(problem.start)} start holds"
    if not 1 <= len(problem.end) <= MAX_FINISH_HOLDS:
        return f"{len(problem.end)} finish holds"
    if len(set(holds)) < len(holds):
        return "hold used in several roles"
    if unknown := sorted(set(holds) - known_holds):
        return f"unknown hold {unknown[0]}"
    if any(row != TOP_ROW for _, row in problem.end):
        return "finish hold not on the top row"
    if problem.grade not in FONT_GRADES:
        return f"unknown grade {problem.grade!r}"
    if problem.repeats < 0:
        return "negative repeats"
    return None


def _drop_duplicates(problems: Iterable[Problem]) -> tuple[list[Problem], list[Rejection]]:
    """Keep the most trustworthy copy: a benchmark first, then the most repeated."""
    best: dict[tuple[tuple[Hold, ...], ...], Problem] = {}
    duplicates: list[Rejection] = []
    ranked = sorted(problems, key=lambda p: (not p.is_benchmark, -p.repeats, int(p.id)))
    for problem in ranked:
        if problem.layout in best:
            kept_id = best[problem.layout].id
            duplicates.append(Rejection(problem.id, f"duplicate of {kept_id}"))
        else:
            best[problem.layout] = problem
    return sorted(best.values(), key=lambda p: int(p.id)), duplicates


def save_problems(problems: Iterable[Problem], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # JSON, not pickle: readable, and it cannot run code when loaded.
    path.write_text(json.dumps([asdict(p) for p in problems]), encoding="utf-8")


def load_problems(path: Path) -> tuple[Problem, ...]:
    roles = ("start", "mid", "end")
    return tuple(
        Problem(**item | {role: tuple(map(tuple, item[role])) for role in roles})
        for item in json.loads(path.read_text(encoding="utf-8"))
    )
