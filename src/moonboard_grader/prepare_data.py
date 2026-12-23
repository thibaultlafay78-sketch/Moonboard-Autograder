"""Build the clean dataset: python -m moonboard_grader.prepare_data"""

import csv
import hashlib
from collections import Counter
from pathlib import Path

from moonboard_grader.data import clean, load_known_holds, load_raw, save_problems

RAW = Path("data/raw/moonboard_2016")
OUT = Path("data/processed/moonboard_2016")
SCRAPE_SHA256 = "19c5322b6d0d446ac63d1291268ff4eb800687dec0df4c3bc63404e3080318ec"


def main() -> None:
    scrape = RAW / "moonGen_scrape_2016_final"
    # A different file could mean different results, or an unsafe one.
    if hashlib.sha256(scrape.read_bytes()).hexdigest() != SCRAPE_SHA256:
        raise SystemExit(f"{scrape} is not the expected file (see docs/data-contract.md)")

    records = load_raw(scrape)
    result = clean(records, load_known_holds(RAW / "HoldFeature2016LeftHand.csv"))

    save_problems(result.problems, OUT / "problems.json")
    with (OUT / "rejected.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "reason"])
        writer.writerows((r.id, r.reason) for r in result.rejected)

    duplicates = sum(r.reason.startswith("duplicate") for r in result.rejected)
    print(f"raw         {len(records)}")
    print(f"repaired    {len(result.repaired)}")
    print(f"impossible  {len(result.rejected) - duplicates}")
    print(f"duplicates  {duplicates}")
    print(f"clean       {len(result.problems)}")
    print(f"benchmarks  {sum(p.is_benchmark for p in result.problems)}")
    print(f"grades      {dict(Counter(p.grade for p in result.problems).most_common())}")


if __name__ == "__main__":
    main()
