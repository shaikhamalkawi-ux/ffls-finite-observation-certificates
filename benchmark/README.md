# Certified FFLS Endpoint-Repair Benchmark (R09.1 public reuse release)

## Cite and reuse
**Ghassan Malkawi — FFLS observation certificate research project.** Certified FFLS Endpoint-Repair Benchmark, version R09.1 (2026-12-27). Cite the specific Git commit; no DOI assigned yet. Original source, synthetic examples and synthetic proof data: CC0-1.0. Sandia derived mathematical records are separately attributed under CC BY 4.0; raw measurements and private row ledgers are not included. No acceptance or external validation of the conference paper is implied.

## What is here
- `certified_cases.json`: 70 original rational synthetic contracts, their families, exact optimal radius/witness, complete rational proof tree, analytic labels where available. Each case is fixed-modal (the supplied mode need not arise from sample means). The 38 zero and 32 positive optima cover coefficient dimensions 1, 2, 3, 4, 6, 8. 17 unique, 10 four-solution, 10 infinite cases have analytic zero labels; one zero case is unlabeled. 18 analytically constructed positive cases are labeled no zero solution; remaining positive cases are certified by the computed value.
- `synthetic_metrics.csv`: numerical MILP and coordinate-bisection on the same maximum endpoint-discrepancy objective, exact witness/reference value, node counts and times. `real_metrics.csv`: newly run comparisons against 56 frozen Sandia contracts (48 primary, eight reference sensitivities; not independent measurements). The original proof trees were independently replayed but no old model fits were repeated. The 56 exact real input families and original proof trees are now public in [public_sandia](public_sandia/README.md). The original public [scientific protocol](../CONFERENCE_REPRODUCIBILITY.md) documents regeneration from raw public source files. Real metrics are aggregate only.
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

## General-purpose use (R09.1, no new large experiments)
The mathematics only uses a fixed modal vector, nonnegative base half-widths, finite support vectors and target intervals in coherent units. No power-specific columns or assumptions are required. `contract.schema.json` documents the interchange format; `contract_cli.py` checks dimensions, ordered endpoints and rational-string inputs before solving. The four `domain_examples.json` templates demonstrate manufacturing, environmental monitoring, networks/operations and mechanical calibration, using invented small numbers; these are **not real-world validation datasets**. Unit labels are informative only. For physical or regulated decisions, the domain assumptions, calibrated uncertainty and externally supported tolerance need separate validation.

```sh
# In the repository root; stdlib-only proof replay (no private Drive access).
python benchmark/replay_public.py --extract /tmp/ffls-sandia
# Then rerun the benchmark's numerical baselines on all 126 mathematical inputs.
python -m pip install -r benchmark/requirements.txt
python benchmark/benchmark_run.py --r07-results /tmp/ffls-sandia
# In a copy; this rewrites CSV/JSON and local timing fields.
python benchmark/test_reuse.py
```

Copy one object (not the entire array) from domain_examples.json to my_contract.json or export your own JSON from the web interface. Then:
```sh
python benchmark/contract_cli.py solve my_contract.json --tau 1/4 --output certificate.json
python benchmark/contract_cli.py verify certificate.json
```
The exact result contains rational bounds, widths, primal/dual proof nodes and decision; an unresolved bracket is not a global proof and exits with code 2. The Python solver may fail on large or ill-conditioned cases; the browser is limited to 1–2 coefficients and 10,000 bases. Browser input is processed locally and can be imported/exported as JSON; browser enumeration is not a full branch-proof file. Do not use Python with -O. No new empirical measurements or change to the R09 paper were made.

## R10 engineer view (no JSON)

[Open Engineer mode](https://shaikhamalkawi-ux.github.io/ffls-finite-observation-certificates/app/engineer.html). The two real Sandia full-cohort examples use the immutable R09.1 comparison records: at an illustrative 4 W tolerance, observed pairs (3.587 W) meet the threshold while Cartesian ranges (5.570 W) do not; at an illustrative 10 W tolerance, selected reference (3.587 W) meets it while full-curve reference (18.705 W) does not. Exact rational radii drive the decision, rather than rounded displays. These are overlapping contracts on the same dataset, not independent new experiments or calibrated acceptance limits. A user can also enter 1–2 coefficients and up to 3 observation groups, each with up to 3 measured joint input vectors, directly in tables. The existing rational browser solver runs locally with the 10,000-basis cap; it returns compatible / incompatible / review using its exact bracket, not a physical-safety decision. Export CSV is optional. Larger cases and full rational proof export use the Python CLI. Regression test: `node app/test_engineer.js` from repository root. The proof data and solvers were not changed.

## R11 — independent NIST industrial case and spreadsheet input

[Exact NIST case and replay](pontius/README.md) supplies two full contracts (linear, quadratic) and a three-level subset of the linear contract. Independent verifier checks rational primal/dual equality and every corner. This adds 3 new industrial contracts outside the locked 126-case benchmark, not three new independent datasets. Run `python benchmark/pontius/verify.py`. The engineer interface imports the first sheet of the provided XLSX template or CSV with the same columns (literal values, no formulas); all processing is on-device. Its small-case cap is unchanged.
