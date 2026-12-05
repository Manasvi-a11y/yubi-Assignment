# Yubi Engineering Campus Challenge – Submission

**Selected Problem:** Problem 1 – High-Precision Bond Pricing Engine  
**Candidate Name:** Manasvi Verma  
**Institution & Roll Identifier:** Vellore Institute of Technology, Bhopal – 23BAI11185  
**GitHub Repository:** https://github.com/Manasvi-a11y/yubi-Assignment  
**Target Commit Hash:** [REPLACE WITH ACTUAL FINAL COMMIT HASH]

## 1. Problem Definition

The objective is to build a deterministic, high-throughput bond pricing engine for fixed-income instruments.

The engine handles financial conventions and calculations, including:

- Day-count conventions and coupon frequencies.
- Business-day adjustment rules.
- Short and long coupon stubs.
- Clean price, dirty price and accrued interest.
- Yield-to-maturity calculation through price inversion.
- Macaulay duration, modified duration, convexity and DV01.
- Price elasticity of demand.

The primary goal is to achieve numerical accuracy, deterministic results, and efficient batch processing.

## 2. Solution Approach and Use Case

The application accepts bond information through CSV files, including coupon rate, maturity date, payment frequency, day-count convention, business-day convention, settlement date and market yield.

The pricing engine performs the following operations:

1. Validates the input bond specifications.
2. Generates coupon cash-flow schedules.
3. Calculates dirty price using discounted future cash flows.
4. Calculates accrued interest and clean price.
5. Solves yield-to-maturity from the calculated price.
6. Computes duration, convexity and DV01.
7. Evaluates price elasticity of demand.
8. Exports results to `output/results.csv`.

A round-trip pricing check verifies that the calculated yield reproduces the original price within the specified numerical tolerance.

**Trade-offs and engineering decisions:**

- IEEE floating-point arithmetic is used instead of Decimal arithmetic for performance. The reported numerical error is approximately 1e-12 against a 1e-10 tolerance; this should be supported by the benchmark comparison.
- The implementation uses pure Python without NumPy, reducing external dependencies and maintaining a reproducible execution environment.
- Multiprocessing is used to improve throughput across independent bond-pricing tasks.
- Discounting follows the selected unadjusted cash-flow date convention, while adjusted business dates are reported separately.

## 3. User Interface Design

The application provides a command-line interface (CLI) with CSV input and output.

The user supplies bond specifications through a CSV file and receives calculated pricing, yield, risk and elasticity metrics in an output CSV file.

A console summary and benchmark report provide additional execution information.

A graphical interface is intentionally excluded because the primary workload is batch-oriented bond pricing.

## 4. System Architecture and Technical Approach

### 4.1 Bond Pricing Formulation

Let:

- m = coupon payments per year.
- y = nominal annual yield.
- r = y/m = periodic yield.
- w = fraction of the current coupon period remaining.
- CF_i = future cash flow.
- i = coupon-period index, starting at zero.

The dirty price is calculated as:

Dirty Price = Σ CF_i × (1+r)^-(w+i)

Accrued interest is calculated using the applicable coupon amount and elapsed day-count fraction.

Clean Price = Dirty Price − Accrued Interest

The implementation uses the applicable day-count convention to determine the coupon-period fractions.

### 4.2 Risk Calculations

The engine calculates:

- Macaulay Duration: Weighted average time of future cash flows.
- Modified Duration: Macaulay Duration divided by (1+r).
- Convexity: Sensitivity of bond price to changes in yield.
- DV01: Approximate price change for a one-basis-point change in annual yield.

DV01 = Modified Duration × Dirty Price × 0.0001

The implementation documents the yield and duration units used in these calculations.

## 4.3 Price Elasticity of Demand

A log-linear demand model is used:

Q = Q0 × e^(βy)

Where β represents the estimated sensitivity of demand to yield.

Using the approximate relationship between price and yield:

Elasticity = −β / Modified Duration

An empirical log-log least-squares estimation is also provided using observed demand and price data.

The theoretical model and empirical estimate are treated separately because their validity depends on the assumptions and quality of the demand data.

### 4.4 Engineering Decisions

**Backward date generation:** Coupon dates are generated backward from maturity, using an end-of-month rule to avoid day-of-month drift.

**Horner evaluation:** The cash-flow pricing calculation uses Horner-style evaluation to achieve O(N) computational complexity per bond.

**Yield solver:** A safeguarded Newton method operates on logarithmic present value within a bisection bracket. The logarithmic transformation improves numerical behaviour for long-duration, low-coupon bonds.

The implementation checks convergence and raises an error when a verified root cannot be obtained.

**Caching:** LRU caching is applied to immutable, frozen and hashable Bond objects to avoid unsafe cache mutation.

## 5. Invariants, Concurrency and Edge Conditions

The implementation reports 49 automated tests covering numerical correctness, date conventions, risk calculations and edge cases.

### 5.1 Numerical Invariants

- Price-to-yield-to-price round-trip error remains within 1e-10 across 1,500 seeded random bond cases.
- Bond price decreases as yield increases for bonds with positive future cash flows within the supported yield domain.
- A par bond produces a price of 100 when coupon rate and yield conventions match under the appropriate settlement conditions.
- Cash-flow conservation is verified against principal and scheduled coupon payments.
- Repeated calculations produce deterministic results under the same execution environment.
- Duration, convexity and DV01 are compared against finite-difference calculations.
- Zero-coupon Macaulay duration equals its maturity under the supported zero-coupon assumptions.
- The solver raises an exception rather than silently returning an unverified root.

### 5.2 Edge Cases Tested

- Month-end and leap-day dates.
- February-end 30/360 conventions.
- Saturday and holiday adjustments.
- Modified-following business-day convention.
- Short first coupon stub.
- Settlement on a coupon date.
- Final coupon period.
- Settlement at or after maturity.
- Negative yields.
- Deep-discount bonds.
- Long-duration monthly zero-coupon bonds.
- Cache isolation.

### 5.3 Concurrency

The pricing functions are designed to be independent and free from shared mutable state.

Independent bond-pricing tasks can therefore be distributed across worker processes without requiring shared-state locks.

The multiprocessing implementation collects and combines worker results for final CSV generation.

## 6. Empirical Benchmarks and Performance Metrics

**Reported benchmark environment:**

- Python: 3.12.3
- Execution environment: Linux container
- CPU allocation: 1 vCPU
- Dataset: 20,000 seeded synthetic bonds
- Maturity range: 40 days to 30 years
- Coupon frequencies: Supported frequencies
- Cache condition: Cold cache
- Operations: Schedule generation, pricing, yield solving and risk calculations.

| Metric | Reported Result |
|---|---|
| Aggregate throughput | Approximately 9,000 bonds/second |
| Latency p50 | 61–67 µs |
| Latency p95 | Approximately 400 µs |
| Latency p99 | Approximately 550 µs |
| Maximum round-trip price error | 1.5e-12 |

Latency is primarily affected by long monthly coupon schedules, which contribute to the higher p95 and p99 values.

These metrics should be reproduced using the final committed implementation and accompanied by the actual benchmark output.

## 7. Trade-off Analysis and Scalability Limits

At higher workloads, the main performance bottlenecks are Python-level cash-flow schedule generation and the per-bond yield-solving loop.

Potential improvements include:

1. Caching reusable coupon schedules.
2. Vectorising calculations for bonds with identical schedules.
3. Moving computationally intensive operations to Rust or Cython.
4. Distributing bond-pricing tasks across multiple processes or workers.
5. Using batch processing to reduce scheduling overhead.

The implementation includes a multiprocessing pattern through its worker configuration.

**Current limitations:**

- Callable bonds are not implemented.
- Amortising bonds are not implemented.
- Floating-rate bonds are not implemented.
- Long first coupon stubs are not implemented.

These are identified as future extensions rather than supported capabilities.

## 8. AI Assistance Audit Log

**Tools used:** Claude (Anthropic) for coding assistance and pytest for automated testing.

AI-generated code was reviewed and tested before integration.

## Issue 1: Yield Solver Numerical Instability

The initial AI-generated solver used plain Newton-Raphson on present value with a bracket of r ∈ (-0.99, 10].

Testing a 20-year monthly zero-coupon bond exposed two problems:

1. Numerical overflow in the discount-factor calculation.
2. Incorrect yield output when the iteration limit was reached without convergence.

The original implementation did not adequately detect non-convergence.

**Correction implemented:**

- Solve logarithmic present value instead of raw present value.
- Restrict the lower yield bracket to prevent numerical overflow.
- Use an exact zero-coupon yield estimate as an initial guess.
- Verify convergence before returning a result.
- Raise an exception when convergence cannot be established.

A regression test was added for the identified failure case.

### Issue 2: Invalid Automated Test

An AI-generated test contained an assertion using `or True`, which made the test pass regardless of the actual result.

This was identified during code review and removed.

The test suite was reviewed to ensure that assertions genuinely validate expected behaviour.

**AI Usage Philosophy:** AI was used as a development assistant, not as a substitute for engineering verification. Generated code and proposed solutions were reviewed through mathematical checks, regression tests and benchmark validation.