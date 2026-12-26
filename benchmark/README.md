# Certified FFLS Endpoint-Repair Benchmark (R09)

## Cite and reuse
**Ghassan Malkawi — FFLS observation certificate research project.** Certified FFLS Endpoint-Repair Benchmark, version R09 (2026-12-27). Cite the specific Git commit; no DOI assigned yet. Original source, synthetic examples and synthetic proof data: CC0-1.0. Sandia data retain their source terms, and raw measurements and private row ledgers are not included. No acceptance or external validation of the conference paper is implied.

## What is here
- `certified_cases.json`: 70 original rational synthetic contracts, their families, exact optimal radius/witness, complete rational proof tree, analytic labels where available. Each case is fixed-modal (the supplied mode need not arise from sample means). The 38 zero and 32 positive optima cover coefficient dimensions 1, 2, 3, 4, 6, 8. 17 unique, 10 four-solution, 10 infinite cases have analytic zero labels; one zero case is unlabeled. 18 analytically constructed positive cases are labeled no zero solution; remaining positive cases are certified by the computed value.
- `synthetic_metrics.csv`: numerical MILP and coordinate-bisection on the same maximum endpoint-discrepancy objective, exact witness/reference value, node counts and times. `real_metrics.csv`: newly run comparisons against 56 frozen Sandia contracts (48 primary, eight reference sensitivities; not independent measurements). The original proof trees were independently replayed but no old model fits were repeated. Exact real input families remain in the authorized project archive; see the original public [scientific protocol](../CONFERENCE_REPRODUCIBILITY.md) for regeneration from the source. Real metrics are aggregate only.
- `verify.py`: optimizer-independent standard-library rational checker; verifies primal feasibility, dual signs/equalities, complete branching coverage, exact original-support corner extrema, and structural cardinality labels. Run Python without -O.
- `ffls_benchmark.py`: general finite-support fixed-modal solver with certified LP trees, numerical direct MILP and coordinate heuristic. Uses scipy and numpy. Any external case with failed reconstruction/caps is labeled unresolved. Not a general fuzzy arithmetic engine.
- `benchmark_run.py`: generate and run corpus, optional `--r07-results PATH` with archived proof treedata.
- `summary.json`, `unresolved.json`: final result counts, and explicit unresolved list (empty for this tested corpus).
- Browser demo [custom solver](../app/benchmark.html): rational small-input oracle (1–2 coefficient dimensions, max 3 blocks of max 3 supports, 10,000-vertex-basis cap). Exact when enumeration completes or meets directed bound; cap = unresolved. Python supports higher dimensions; tested on anchored sparse synthetic examples, not dense general scaling.

```sh
python -m pip install numpy scipy
cd benchmark
python verify.py
python benchmark_run.py
# Optional real comparison: python benchmark_run.py --r07-results /path/to/authorized/R07/results
```

```python
from ffls_benchmark import contract, solve, encode
import json
C = {"mode":["0"],"halfwidth":["0"],"groups":[
  {"support":[["1"]],"target":["-1","1"]},
  {"support":[["1"]],"target":["-3/2","3/2"]}]}
r=solve(contract(C))
print(r["status"],r["upper"])  # exact 1/4
```

All numerical methods are scored by the *same* max absolute endpoint error, checked by rational evaluation of the returned nonnegative widths. Match tolerance: 1e-6(1+|E*|) in the respective displayed units; exact tree check uses equality, not tolerance. The coordinate method adapts bisection to the objective here; it does not reproduce Akdemir (2023), whose error is summed. Pilot used global plateau tie breaking; final method avoids constant unaffected families during single-coordinate search (the local change cannot increase the global optimum of that coordinate). Final numerical results: 70/70 synthetic and 56/56 Sandia MILP matches; 54/70 and 28/56 coordinate matches. Reported CPU times are local run descriptions, not hardware-independent rankings. The benchmark does not claim prediction superiority, metrological truth, free-mode optimization, or general large-dimensional scalability.

## Mathematical decision
For each fixed contract, compare exact minimum E* with a pre-specified tolerance tau. For several admissible measurement conventions, all-compatible iff tau >= maximum radius; all-incompatible iff tau < minimum radius; else review the measurement construction. A compatible endpoint contract is not a physical safety or prediction guarantee.
