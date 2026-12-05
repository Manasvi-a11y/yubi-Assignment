"""Deterministic synthetic bond generator (seeded). Used for the sample CSV and benchmarks."""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta

from .daycount import CONVENTIONS

BDCS = ("following", "modified_following", "preceding", "unadjusted")


def random_bond_rows(n: int, seed: int = 7):
    rng = random.Random(seed)
    base = date(2026, 1, 15)
    for i in range(n):
        settle = base + timedelta(days=rng.randint(0, 700))
        maturity = settle + timedelta(days=rng.randint(40, 365 * 30))
        zero = rng.random() < 0.08
        yield {
            "id": f"B{i:06d}",
            "coupon": 0.0 if zero else round(rng.uniform(0.0, 0.12), 4),
            "issue": "",
            "maturity": maturity.isoformat(),
            "frequency": rng.choice((1, 2, 2, 4, 12)),
            "daycount": rng.choice(CONVENTIONS),
            "bdc": rng.choice(BDCS),
            "settlement": settle.isoformat(),
            "yield": round(rng.uniform(-0.005, 0.15), 5),
        }


FIELDS = ["id", "coupon", "issue", "maturity", "frequency", "daycount", "bdc", "settlement", "yield"]

if __name__ == "__main__":
    import sys
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    path = sys.argv[2] if len(sys.argv) > 2 else "data/bonds_sample.csv"
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(random_bond_rows(n))
    print(f"wrote {n} bonds to {path}")
