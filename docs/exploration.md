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

## A gap is worse when you cannot match

The largest gap ignores how good the launch hold is. On a good hold you can match hands and then reach far;
on a bad one, the moving hand has to come from further away. `match_aware_reach` models this by moving the
starting point from the nearest lower hold towards the second nearest as the launch hold gets worse.

| Feature | Rank correlation with grade | Cross-validated MAE |
|---|---|---|
| Largest gap | 0.41 | 1.198 |
| Match-aware reach | 0.56 | 1.161 |
| Reversed on purpose (good holds treated as bad) | 0.27 | 1.218 |
| Largest gap and match-aware reach | | 1.156 |
| Both, plus crossed and open moves | | 1.153 |

MAE comes from 5-fold gradient boosting that also sees the number of holds and the mean and worst hold
scores. Match-aware reach beat the largest gap in all five folds. Part of its gain may come from
including the launch hold's quality at all.

- **Sideways gaps are not special, as far as we can tell.** Vertical gaps interact with hold quality at least
  as much, and the sideways effect changes sign between a linear and a logistic model.
- **Crossed moves look harder, but add little.** With similar holds and gap, each likely crossed move goes
  with a grade about 0.18 higher than an open one. Predictions barely improve. Hands are guessed from the
  hold scores, and about half the holds suit both hands equally.

These are exploration results: over a dozen features were compared on the same problems, so the best one
looks slightly better than it is. They came from one-off scripts that are not in the repository, and need
confirming on the validation split.

## Ideas from the literature

We read [Petashvili and Rodda (2023)](https://arxiv.org/abs/2311.12419) and related work, then tried their
ideas on our data. Each row adds one idea to the number of holds, the mean and worst hold score, the largest
gap and match-aware reach.

| Added feature | Source | Cross-validated MAE |
|---|---|---|
| None | | 1.156 |
| Learned hold grade: average grade of the problems using each hold | ClimbGen, Kilter study | 1.088 |
| Hand sequence: hardest move and total effort of the easiest left/right sequence | BetaMove, ClimbGen | 1.109 |
| Footholds: quality of the holds within foot range | ClimbGen | 1.109 |
| Path shape: average move, total length, zigzag, width | Kilter study | 1.133 |
| Second hold rating, from `HoldFeature2016.xlsx` | BetaMove data | 1.141 |
| Start height, number of start and finish holds | Our addition | 1.152 |
| All of the above | | 1.031 |

Every addition helped in all five folds. None of these features is in the code yet.

- **Footholds and hand sequence were our biggest gaps.** The average foothold score is the strongest single
  feature so far (rank correlation -0.69), though it also rises when many good holds are close together.
- **The learned hold grade can leak.** It is made from the labels, so it must be computed from training
  problems only, as it was here.
- **Hard problems may be underestimated.** The BetaMove authors saw this above V8 and suggest that a single
  very hard move sets the grade. Check the error for each grade.
- **Human level is modest.** In their small test, experts grading by eye were exactly right 45% of the time
  and within one grade 87.5% of the time, on the V scale.
- **Do not compare our MAE with the 0.86 of Petashvili and Rodda.** They measured it on benchmarks, and they
  stopped training based on that same test set, so it is probably optimistic.

As above, these numbers come from one-off scripts and need confirming on the validation split.

Sources: [BetaMove (Duh and Chang, 2021)](https://arxiv.org/abs/2102.01788);
[ClimbGen (2026)](https://doi.org/10.1145/3801727.3844922);
[Kilter Board study (Heijari, 2026)](https://aaltodoc.aalto.fi/items/24254981-3c89-4293-898b-42f747844bfd).
We could not get the full theses by Stapel (2023) and Kempen (2018).

## The board

![Hold usage and grade](figures/board.png)

F5 is used in about a third of all problems. The right-hand board shows which holds appear in harder
problems; it does not prove that those holds cause the difficulty.
