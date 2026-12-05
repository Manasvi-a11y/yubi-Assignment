"""End-to-end run: price sample bonds, round-trip the yield, compute risk,
show an elasticity demo, then benchmark throughput/latency on synthetic bonds.

    python -m src.main [--data CSV] [--out CSV] [--bench N] [--seed S]
"""
from __future__ import annotations

import argparse
import csv
import os
import statistics
import time
from datetime import date

from .elasticity import elasticity_from_yield_demand, fit_constant_elasticity
from .gen_data import random_bond_rows
from .pricer import Bond, build_context, price_from_yield
from .risk import risk_measures
from .solver import yield_from_clean


def _d(s: str):
    return date.fromisoformat(s) if s else None


def process_row(row: dict) -> dict:
    bond = Bond(coupon=float(row["coupon"]), maturity=_d(row["maturity"]),
                frequency=int(row["frequency"]), daycount=row["daycount"],
                bdc=row["bdc"], issue=_d(row["issue"]))
    ctx = build_context(bond, _d(row["settlement"]))
    y = float(row["yield"])
    px = price_from_yield(ctx, y)
    y_back = yield_from_clean(ctx, px.clean)
    px_back = price_from_yield(ctx, y_back)
    rk = risk_measures(ctx, y)
    return {"id": row["id"], "clean": px.clean, "dirty": px.dirty, "accrued": px.accrued,
            "ytm_solved": y_back, "roundtrip_price_err": abs(px_back.clean - px.clean),
            "macaulay": rk.macaulay, "modified": rk.modified,
            "convexity": rk.convexity, "dv01": rk.dv01}


def run_sample(path: str, out: str) -> list[dict]:
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    results = [process_row(r) for r in rows]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(results[0].keys()))
        w.writeheader()
        for r in results:
            w.writerow({k: (f"{v:.10f}" if isinstance(v, float) else v) for k, v in r.items()})
    return results


def _chunk(rows: list) -> int:
    for r in rows:
        process_row(r)
    return len(rows)


def benchmark_parallel(n: int, seed: int, workers: int) -> None:
    from multiprocessing import Pool
    rows = list(random_bond_rows(n, seed))
    chunks = [rows[i:i + 1000] for i in range(0, n, 1000)]
    t0 = time.perf_counter()
    with Pool(workers) as pool:
        done = sum(pool.map(_chunk, chunks))
    total = time.perf_counter() - t0
    print(f"  parallel   : {done / total:,.0f} bonds/s on {workers} workers (incl. pool start-up)")


def benchmark(n: int, seed: int) -> None:
    rows = list(random_bond_rows(n, seed))
    build_context.cache_clear()
    lat = []
    t0 = time.perf_counter()
    for r in rows:
        s = time.perf_counter()
        process_row(r)
        lat.append(time.perf_counter() - s)
    total = time.perf_counter() - t0
    lat.sort()
    q = lambda p: lat[min(len(lat) - 1, int(p * len(lat)))] * 1e6
    print(f"\nBenchmark: {n} synthetic bonds (seed={seed}), single process, cold cache")
    print(f"  throughput : {n / total:,.0f} bonds/s  (schedule+price+solve+risk)")
    print(f"  latency us : p50={q(0.50):.0f}  p95={q(0.95):.0f}  p99={q(0.99):.0f}  mean={statistics.fmean(lat) * 1e6:.0f}")


def elasticity_demo(results: list[dict]) -> None:
    mod = results[0]["modified"]
    e_model = elasticity_from_yield_demand(beta=15.0, modified_duration=mod)
    prices = [90, 95, 100, 105, 110]
    qty = [1000 * (p / 100) ** -2.5 for p in prices]
    print("\nElasticity demo")
    print(f"  model  e = -beta/D_mod = {e_model:.3f}  (beta=15, D_mod={mod:.3f})")
    print(f"  fitted e from price/qty data = {fit_constant_elasticity(prices, qty):.3f} (true -2.5)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/bonds_sample.csv")
    ap.add_argument("--out", default="output/results.csv")
    ap.add_argument("--bench", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    a = ap.parse_args()

    res = run_sample(a.data, a.out)
    print(f"Priced {len(res)} bonds -> {a.out}")
    print(f"{'id':8} {'clean':>10} {'dirty':>10} {'accrued':>9} {'ytm':>9} {'modDur':>8} {'DV01':>8}")
    for r in res[:5]:
        print(f"{r['id']:8} {r['clean']:10.4f} {r['dirty']:10.4f} {r['accrued']:9.4f} "
              f"{r['ytm_solved']:9.5f} {r['modified']:8.3f} {r['dv01']:8.5f}")
    print(f"Max price->yield->price round-trip error: {max(r['roundtrip_price_err'] for r in res):.2e}")
    elasticity_demo(res)
    if a.bench > 0:
        benchmark(a.bench, a.seed)
        if a.workers > 1:
            benchmark_parallel(a.bench, a.seed, a.workers)


if __name__ == "__main__":
    main()
