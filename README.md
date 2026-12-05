# Problem 1 – High-Precision Bond Pricing Engine

Deterministic bond pricing in pure Python (stdlib only; `pytest` is the single dev dependency, pinned).

## One-command run
```bash
docker build -t yubi-bond-engine . && docker run --rm yubi-bond-engine   # builds, runs tests, prices sample data, benchmarks
```
Without Docker (Windows/Mac/Linux, Python 3.12):
```bash
python -m venv .venv && .venv\Scripts\activate   # (source .venv/bin/activate on Mac/Linux)
pip install -r requirements.txt
python -m src.main        # or: make run
python -m pytest -q       # or: make test
```
Runtime: ~10 seconds end to end.

## Execution flow
```
data/bonds_sample.csv ─► build_context (schedule.py + daycount.py)
                      ─► price_from_yield (pricer.py)  ─► clean / dirty / accrued
                      ─► yield_from_clean (solver.py)  ─► round-trip check
                      ─► risk_measures (risk.py)       ─► duration, convexity, DV01
                      ─► output/results.csv  + elasticity demo + benchmark
```

## Modules
| File | Responsibility |
|---|---|
| `src/daycount.py` | 30/360US, 30E/360, ACT/360, ACT/365F, ACT/ACT (ISDA) |
| `src/schedule.py` | Backward date generation, EOM rule, short-first stubs, business-day rules, holiday calendars |
| `src/pricer.py` | Clean/dirty price and accrued from yield; cash-flow table |
| `src/solver.py` | YTM: Newton on ln(PV) inside a bisection bracket; raises on non-convergence |
| `src/risk.py` | Macaulay, modified duration, convexity, DV01 |
| `src/elasticity.py` | Price elasticity of demand (empirical fit + yield-demand model) |
| `src/main.py` | End-to-end runner and benchmark |
| `src/gen_data.py` | Seeded synthetic bond generator (`python -m src.gen_data 200 data/bonds_sample.csv`) |

## Conventions
All amounts per 100 face. Discounting uses unadjusted accrual dates (street convention); business-day-adjusted dates are reported by `cashflow_table`. A coupon dated on the settlement date is treated as already paid (accrued = 0). Compounding frequency equals coupon frequency.

## Not implemented (deliberate scope)
Callable, amortizing and floating-rate bonds, and long first stubs.
