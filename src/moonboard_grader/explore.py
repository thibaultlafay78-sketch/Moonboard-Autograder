"""Draw the exploration charts: python -m moonboard_grader.explore

Benchmarks are left out: they are the test set, and designing features after studying them would
make the final score too optimistic.
"""

from collections import defaultdict
from pathlib import Path
from statistics import quantiles

import matplotlib

matplotlib.use("Agg")  # Draw straight to files; no window needed.
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from moonboard_grader.data import Problem, load_hold_scores, load_problems
from moonboard_grader.features import all_holds, hold_count, largest_gap, mean_hold_score
from moonboard_grader.grades import FONT_GRADES, grade_to_index

RAW = Path("data/raw/moonboard_2016")
CLEAN = Path("data/processed/moonboard_2016/problems.json")
OUT = Path("docs/figures")

BLUE, INK, MUTED, GRID, AXIS = "#257de0", "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUES = LinearSegmentedColormap.from_list("blues", ["#cce3fd", "#6aabf1", "#257de0", "#0e3d7e"])
MIN_GROUP = 100  # Smaller grades give averages that are mostly luck.


def main() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "text.color": INK,
            "axes.labelcolor": MUTED,
            "axes.edgecolor": AXIS,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.axisbelow": True,
            "axes.titlelocation": "left",
            "axes.titlesize": 11,
        }
    )
    OUT.mkdir(parents=True, exist_ok=True)
    problems = [p for p in load_problems(CLEAN) if not p.is_benchmark]
    scores = load_hold_scores(
        RAW / "HoldFeature2016LeftHand.csv", RAW / "HoldFeature2016RightHand.csv"
    )
    by_grade: dict[str, list[Problem]] = defaultdict(list)
    for problem in problems:
        by_grade[problem.grade].append(problem)
    grades = [g for g in FONT_GRADES if g in by_grade]

    draw_grades(by_grade, grades, len(problems))
    draw_unrepeated(by_grade, grades)
    draw_features(by_grade, [g for g in grades if len(by_grade[g]) >= MIN_GROUP], scores)
    draw_board(problems)
    print(f"{len(problems)} problems, figures in {OUT}")


def save(fig: plt.Figure, name: str) -> None:
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_grades(by_grade, grades, total) -> None:
    counts = [len(by_grade[g]) for g in grades]
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(grades, counts, color=BLUE, width=0.7)
    for i, count in enumerate(counts):
        ax.text(i, count + 120, f"{count:,}", ha="center", fontsize=8, color=MUTED)
    ax.set(title=f"A third of problems are 6B+ (n = {total:,})", ylabel="Problems")
    ax.yaxis.grid(True, color=GRID)
    save(fig, "grades.png")


def draw_unrepeated(by_grade, grades) -> None:
    share = [100 * np.mean([p.repeats == 0 for p in by_grade[g]]) for g in grades]
    labels = [f"{g}\n{len(by_grade[g]):,}" for g in grades]
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(labels, share, color=BLUE, width=0.7)
    ax.set(title="Harder grades are confirmed less often", ylabel="Never repeated (%)")
    ax.tick_params(axis="x", labelsize=8)
    ax.set_xlabel("Grade, with number of problems")
    ax.yaxis.grid(True, color=GRID)
    save(fig, "unrepeated.png")


def draw_features(by_grade, grades, scores) -> None:
    panels = [
        (
            "Harder problems use worse holds",
            "Mean hold score",
            lambda p: mean_hold_score(p, scores),
        ),
        ("...have longer reaches", "Largest gap (squares)", largest_gap),
        ("...and slightly fewer holds", "Number of holds", hold_count),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, (title, label, feature) in zip(axes, panels, strict=True):
        quartiles = [quantiles([feature(p) for p in by_grade[g]], n=4) for g in grades]
        low, middle, high = zip(*quartiles, strict=True)
        ax.fill_between(grades, low, high, color=BLUE, alpha=0.18, linewidth=0)
        ax.plot(grades, middle, color=BLUE, linewidth=2, marker="o", markersize=5)
        ax.set(title=title, ylabel=label)
        ax.tick_params(axis="x", labelsize=8)
        ax.yaxis.grid(True, color=GRID)
    fig.text(0.5, -0.02, "Line: median. Band: middle half of problems.", ha="center", color=MUTED)
    fig.tight_layout()
    save(fig, "features.png")


def draw_board(problems) -> None:
    uses: dict[tuple[int, int], list[int]] = defaultdict(list)
    for problem in problems:
        for hold in all_holds(problem):
            uses[hold].append(grade_to_index(problem.grade))
    panels = [
        ("How often each hold is used", "Problems", lambda g: len(g), None),
        ("Average grade of problems using it", "", lambda g: float(np.mean(g)), FONT_GRADES),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(11, 8))
    for ax, (title, label, measure, names) in zip(axes, panels, strict=True):
        board = np.full((18, 11), np.nan)
        for (column, row), used_in in uses.items():
            board[row, column] = measure(used_in)
        image = ax.imshow(board, origin="lower", cmap=BLUES)
        ax.set_xticks(range(11), list("ABCDEFGHIJK"))
        ax.set_yticks(range(18), range(1, 19))
        ax.set_xticks(np.arange(-0.5, 11), minor=True)
        ax.set_yticks(np.arange(-0.5, 18), minor=True)
        ax.grid(which="minor", color="white", linewidth=2)
        ax.tick_params(which="both", length=0)
        ax.spines[:].set_visible(False)
        ax.set_title(title)
        bar = fig.colorbar(image, ax=ax, shrink=0.6, label=label)
        bar.outline.set_visible(False)
        if names:
            ticks = range(int(np.ceil(np.nanmin(board))), int(np.nanmax(board)) + 1)
            bar.set_ticks(list(ticks), labels=[names[i] for i in ticks])
    fig.text(0.5, 0.13, "White squares have no hold.", ha="center", color=MUTED)
    save(fig, "board.png")


if __name__ == "__main__":
    main()
