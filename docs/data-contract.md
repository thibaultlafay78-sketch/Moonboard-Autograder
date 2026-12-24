# Data contract: MoonBoard 2016, 40°

What the data is, and what we may use it for. Code must follow this file.

## Source

[jrchang612/MoonBoardRNN](https://github.com/jrchang612/MoonBoardRNN), folder `raw_data`, downloaded
2026-12-23 to `data/raw/moonboard_2016/`.

| File | Content | SHA-256 (start) |
|---|---|---|
| `moonGen_scrape_2016_final` | 30,642 problems (pickle) | `19c5322b6d0d446a` |
| `HoldFeature2016LeftHand.csv` | Expert score per hold, left hand | `5d7e17bf990e7a76` |
| `HoldFeature2016RightHand.csv` | Expert score per hold, right hand | `5ee57e432cc27b32` |
| `HoldFeature2016.xlsx` | Second rating per hold, by pull direction (see Hold scores) | `d59dc8bb42bfd097` |

**Licence:** the repository is Apache-2.0, but its authors scraped the problems from the MoonBoard
website. Their licence may not cover that content, so we use it locally and do not redistribute it.

**Safety:** a pickle can run code when loaded. This one was scanned and holds only plain data. Load it
with an unpickler that blocks all imports, and check the hash first.

## Fields

One row is one problem; the key is the problem ID.

| Field | Use |
|---|---|
| `start`, `mid`, `end` | **Input.** Lists of `[column, row]`; column 0-10, row 1-17 as observed |
| `grade` | **Label** |
| `is_benchmark` | Splitting only: benchmarks are the test set |
| `repeats` | Filtering or weighting only |
| `user_grade` | Analysis only. It is nearly the answer, so using it as input is leakage |
| `setter`, `url` | **Drop.** Names and cities are personal data |

`repeats`, `user_grade` and `is_benchmark` do not exist for a brand-new problem, so the model must
never see them as inputs.

## Cleaning rules

Applied in this order by `moonboard_grader.data.clean`:

1. **Repair:** remove holds listed more than once in the same role. 20 kept problems needed this,
   including 2 benchmarks; some were one problem saved three or four times over.
2. **Reject impossible problems:** not 1-2 start holds, not 1-2 finish holds, a finish hold off the top
   row, a hold in two roles, an unknown hold or an unknown grade. 2 problems.
3. **Remove duplicates:** for identical layouts, keep the benchmark, else the most repeated. 70 problems.

30,642 raw problems become 30,570, with all 367 benchmarks kept. Every removal and its reason is written to
`data/processed/moonboard_2016/rejected.csv`.

## Hold scores

The hold files call their score `Difficulties`, but **a higher score means a better hold**: harder problems
use holds with lower scores. We take the better of the two hands. The scores are the opinion of a few
climbers, not a measurement.

`HoldFeature2016.xlsx` holds a second rating: six digits per hold. The authors' code implies that digits 1 to 5
rate the hold by pull direction, from the left hand's side to the right hand's. The sixth is not explained. The
code does not use this file yet.

## Known issues

- 6B+ is 33% of problems; 8A and above is under 1%.
- 5,525 problems have no repeats, so nobody confirmed the grade.
- About 50 problems use the same holds as another with different roles: keep them on the same side of the
  split.
- Only 367 benchmarks, so test scores carry roughly ±4 points of uncertainty.
- 8B+ looks unreliable: its 24 problems use better and more holds than 8A, and most were never repeated.
- 9 problems are graded 6B, below the board's usual 6B+ minimum.
- 140 holds have expert scores. One more position appears in the raw data, in a single rejected problem;
  a paper lists 142 holds for this board.
- The scrape dates from about 2020, so newer problems are missing.
