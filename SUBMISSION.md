# Problem 1 – High-Precision Bond Pricing Engine

**Candidate Name:** Manasvi Vema
**Institution & Roll Identifier:** [College Name | Roll Number]
**GitHub Repository Link:** https://github.com/Manasvi-a11y/yubi-Assignment
**Target Commit Hash:** [run `git rev-parse HEAD` after final push]

## 1. Problem Definition
Build a deterministic, high-throughput pricer for fixed-income instruments: handle term-sheet conventions (day counts, coupon frequency, business-day rules, stubs), produce clean/dirty price and accrued interest, invert price to yield, report risk, and model price elasticity of demand.

## 2. Solution Approach with Use Case
1. User supplies bonds (coupon, maturity, frequency, day count, business-day rule, settlement, market yield) as CSV.
2. Engine builds the cash-flow schedule, prices from yield, solves yield back from the clean price (self-check), and computes Macaulay/modified duration, convexity and DV01.
3. Output goes to `output/results.csv`; a console summary and benchmark follow.

**Trade-offs:** IEEE floats over `Decimal` (about 20x faster; error ~1e-12 against a 1e-10 tolerance). Pure Python with no NumPy, so the build has a single pinned dependency and exact reproducibility; throughput is bought with multiprocessing instead. Discounting uses unadjusted dates (street convention), while adjusted dates are reported separately.

## 3. User Interface Design
CLI plus CSV in/out. No GUI, since the workload is batch pricing.

## 4. System Architecture & Technical Approach
**Formulation.** With m coupons/year, r = y/m, w = fraction of the current period remaining, and cash flows CF_i:
Dirty = Σ CF_i (1+r)^-(w+i); Accrued = coupon × elapsed fraction; Clean = Dirty − Accrued.
Modified duration = Macaulay/(1+r); DV01 = D_mod × Dirty × 1e-4.
**Elasticity:** with demand log-linear in yield, Q = Q0·e^(βy), elasticity = −β/D_mod. An empirical log-log least-squares fit is also provided.

**Choices.**
- Backward date generation from maturity with an end-of-month rule avoids day-of-month drift.
- Horner evaluation gives O(N) pricing per bond.
- The solver is Newton on ln PV(r) inside a bisection bracket. PV is convex and decreasing, so the bracket guarantees convergence; the log transform fixes slow Newton convergence on long, low-coupon bonds. The bracket is tightened per bond so (1+r)^-N cannot overflow.
- `lru_cache` on immutable `Bond` objects is safe because bonds are frozen and hashable.

## 5. Invariants, Concurrency & Edge Conditions
**Invariants (49 tests):**
- price → yield → price within 1e-10 (1,500 random bonds, all conventions).
- Price strictly decreasing in yield.
- Par bond when coupon = yield.
- Cash-flow conservation: Σ flows = 100 + total coupons.
- Bit-exact determinism.
- Duration, convexity and DV01 match finite differences.
- Zero-coupon Macaulay duration = maturity.
- The solver raises rather than returning an unverified root.

**Edge cases tested:** month-end and leap-day dates, Feb-end 30/360 rules, Saturday/holiday adjustment with modified following, short first stub, settlement on a coupon date, last coupon period, settlement at or after maturity, negative yields, deep discounts, 30-year monthly zeros, cache isolation.
**Concurrency:** all functions are pure; there is no shared mutable state, so processes parallelise without locks.

## 6. Empirical Benchmarks & Performance Metrics
Environment: Python 3.12.3, 1 vCPU Linux container, 20,000 seeded synthetic bonds (maturity 40 days to 30 years, all frequencies and conventions, 8% zero-coupon), cold cache, schedule + price + yield solve + risk per bond.

| Metric | Result |
|---|---|
| Throughput (1 core) | about 9,000 bonds/s |
| Latency p50 / p95 / p99 | 61–67 µs / about 400 µs / about 550 µs |
| Max round-trip price error | 1.5e-12 |

Latency is dominated by long monthly schedules (p99). [Replace with your own machine's numbers and core count after running `python -m src.main`.]

## 7. Trade-Off Analysis & Scalability Limits
At 10× load (about 100k bonds/s) the bottleneck is Python-level schedule generation and the per-bond solver loop, not memory. **Remediation:**
- Cache schedules by (maturity, frequency, conventions) and share them across bonds.
- Vectorise pricing and the solver over bonds with identical schedules (NumPy matrix of discount factors).
- Move the hot path to Rust or Cython.
- Shard bonds across processes or workers (`--workers` flag already shows this pattern).
Not implemented: callable, amortizing and floating-rate bonds, and long first stubs.

## 8. AI Assistance Audit Log
**Tools:** Claude (Anthropic) for code generation, plus pytest.
**Flawed AI output, diagnosed and fixed:** The first solver used plain Newton-Raphson on PV with a bracket of r ∈ (−0.99, 10]. On a 20-year monthly zero-coupon bond it (a) overflowed in `(1+r)^-N` for large N, and after clamping (b) silently returned a wrong yield (−193%) because Newton on an exponential function moves only about 1/N of the distance per step and hit the iteration cap without raising. The benchmark's round-trip error exposed it (1e151). Fix: solve ln PV, bound the bracket by exp(−600/N), seed with the exact zero-coupon guess, and raise on non-convergence. A regression test now covers it. A second AI slip was a test asserting `... or True` (always passing), which I removed during review.
