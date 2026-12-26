# R09 — Certified FFLS Endpoint-Repair Benchmark

**New:** [70 certified synthetic contracts, exact proof trees, same-objective numerical comparisons, checker, and Python solver](benchmark/README.md). [Open the browser benchmark/custom solver](https://shaikhamalkawi-ux.github.io/ffls-finite-observation-certificates/app/benchmark.html). Numerical MILP matches all 126 tested synthetic and inherited Sandia contracts; the adapted coordinate-bisection baseline matches 82. All raw data remain at source; the original evidence and R07 protocol below are preserved. Cite the benchmark folder at this release commit; DOI not yet assigned.

---

# Exact endpoint-repair certificates for dependence-preserving FFLS (R07)

Research software release under Shaikha Malkawi's GitHub account. Parent article: [Verified Cardinality of Fully Fuzzy Linear Systems](https://doi.org/10.1109/ACCESS.2026.3742651). [Research app](https://shaikhamalkawi-ux.github.io/ffls-finite-observation-certificates/app/).

## R07 | independent Sandia PV-IV-EL evidence
- 613 current + 438 reference traces, 4,195,783 technical points; 474 later curves / 322 physical modules eligible for retrospective prediction.
- 48/48 primary fixed-modal global endpoint radii exact and positive; 288 rational certified branch nodes. 24 exact endpoint-stability comparisons and 20 permutation controls.
- Full raw/reference-scaled repair: paired 3.586687 W, Cartesian 5.570342 W; all twelve corresponding comparisons lower under pairing. Ratio repair unchanged under support choice.
- Post-audit reference sensitivity: all eight exact (60 nodes); ratio optima become zero, W repair rises to 18.704545 (paired) or 20.257098 (Cartesian). Not a correction or measurement truth claim.
- 52 physical minimax exact fits; 9,480 held-out prediction records; no uniform superiority over OLS/NNLS/no-change. Five module-hash and 21 family holdouts.
- 110 archived R06 primary cases retained, not rerun, yielding 158 cumulative primary scenarios. Eight sensitivity cases are additional, overlapping scenarios and not independent samples.

## Reproduce new R07 experiments only
Install requirements, download the four unchanged electrical inputs from [Sandia OEDI PV-IV-EL](https://data.openei.org/submissions/8378), DOI 10.11578/3818365 (CC BY 4.0; Byford et al.). Place AnonDB.csv, AnonDB_descriptions.xlsx, IV.zip and RefIV.zip in data/. Source hashes: source_evidence/R07_SOURCE_PUBLIC.json. No EL imagery needed.

    python -m pip install -r requirements.txt
    python src/r07_sandia.py
    python src/r07_ffls.py
    python src/r07_reference_sensitivity.py
    python src/check_r07.py
    python src/check_r07_sensitivity.py
    python src/check_r07_fits.py
    python src/make_r07_release.py
    node tests/test_r07_app.js

The separate checkers validate the exact result, rather than accepting optimizer status. Public aggregate data: results/r07_public_summary.json. Exact logs, raw inputs, machine proof trees and row-level ledgers are in the private research package; reproduce them from public sources with provided scripts. Source rights remain with the source providers. Original software CC0. R07 protocol includes the post-audit sensitivity separately. No Qatar data included. Fixed-mode finite support result; no free/singular-modal, calibrated uncertainty or universal prediction claim.
