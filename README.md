# Moonboard Autograder

Predicts the grade of a MoonBoard problem from its holds. An educational project.

## Scope

- **Now:** MoonBoard 2016 at 40°.
- **Later:** other editions, each added with its own training data.
- **Not a goal:** grading boards the model was never trained on.

## Success criteria (set before training any model)

| Measure | Meaning | Target |
|---|---|---|
| MAE | Average error, in grades | Beat the simple baselines; published reference is 0.86 |
| Within one grade | Share of predictions off by at most one | About 84% (published reference) |
| MAE per grade | Error on hard problems, not only common ones | Reported every time |

References: [Board-to-Board](https://arxiv.org/abs/2311.12419), 2016 benchmarks. Its test set differs
from ours, so the comparison is approximate.

What the data looks like: [docs/exploration.md](docs/exploration.md).

## Setup (Windows)

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.lock
.venv\Scripts\python -m pip install -e .
.venv\Scripts\python -m pytest
```

## Data

Data is not in this repository. Download the files listed in
[docs/data-contract.md](docs/data-contract.md), then build the clean dataset:

```powershell
.venv\Scripts\python -m moonboard_grader.prepare_data
```
