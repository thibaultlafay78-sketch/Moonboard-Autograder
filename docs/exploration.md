# Exploring the 2016 data

30,203 cleaned problems. The 367 benchmarks are left out because they are the test set.
Recreate the figures with `python -m moonboard_grader.explore`.

## Most problems are at the easy end

![Problems per grade](figures/grades.png)

A third are 6B+, the lowest grade the 2016 board normally allows, so it may also hold easier problems.

| Always answering | Exact | Within one grade | MAE |
|---|---|---|---|
| 6B+ (most common) | 33% | 46% | 2.21 |
| 6C+ (the median) | 15% | 41% | 1.80 |

A model has to beat these. Which one looks better depends on the metric.

## Hard grades are less certain

![Problems never repeated](figures/unrepeated.png)

About half of 8A problems, and most above it, were never repeated.

## What goes with difficulty

![Features by grade](figures/features.png)

| Feature | Rank correlation with grade |
|---|---|
| Mean hold score | -0.52 |
| Largest gap | 0.41 |
| Number of holds | -0.28 |

The bands overlap a lot: no single feature separates neighbouring grades. Grades with fewer than 100
problems are not drawn.

## The board

![Hold usage and grade](figures/board.png)

F5 is used in about a third of all problems. The right-hand board shows which holds appear in harder
problems; it does not prove that those holds cause the difficulty.
