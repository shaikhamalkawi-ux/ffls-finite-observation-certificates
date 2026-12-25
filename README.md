# Exact face certificates for dependence-preserving fuzzy linear systems (R05)

**R05 – 25 December 2026** · Research software, author list pending confirmation. [Parent FFLS article](https://doi.org/10.1109/ACCESS.2026.3742651) · [Ghassan Malkawi — Application](https://shaikhamalkawi-ux.github.io/ffls-finite-observation-certificates/app/). Prior R04 remains in README_R04.md and Git history.

## Scientific result
A compact containment polytope over asymmetric additional widths allows an exact zero test using endpoint-labelled active faces. For a fixed modal vector, each zero solution lies on a simultaneous labelled face; a vertex exists iff the zero set is nonempty, and two distinct zero vertices sharing one active inequality per label imply a continuum. Otherwise the finite set consists precisely of the qualifying vertices. The original triangular arithmetic and measured paired-support extension are not interchangeable. The algorithm handles the two-coefficient fixed-modal case; no general singular-modal solver or exact positive-radius optimizer is claimed.

- 54 inherited R04 cases (27,351 admitted Mexico/Switzerland records); 42 directed obstructions plus 12 previously unresolved now exactly obstructed by faces. New codes retain rational attainable upper and sufficient lower certificates, not unjustified optimal repair.
- Two additional archives: NREL CFV 2014 raw characterization grid (20 modules, 360 measured grid nodes; 2 incomplete sheets excluded); OptimalPV from Zenodo (1,360 complete curves, Spain 360 and Finland 1,000; 100 singleton records excluded). All 52 new scopes are obstructed despite passing paired and Cartesian minimum-support nonnegative power gates. Full and training scopes overlap.
- Recompute sampled MPP from V/I curves. Both zero-crossing endpoints measurable for 148 of 1,360; no product-bound violations among those 148; remaining 1,212 unassessable. Not extrapolated or calibrated. 53 repeated timestamp excess. No point-level train/test split.
- Compare actual pairs, Cartesian marginals and 10 within-block interaction shuffles. Exact constrained nonnegative prediction minimax and independent rational certificates; held irradiance nodes and whole-module STC-normalized holdout. OLS has lower median held-module MAE than minimax (1.32 vs 1.71 W). A separate leave-country-out absolute-W stress test, without target fitting or scaling, yields large errors (Spain-to-Finland OLS 33.22 W and minimax 64.25 W file-median MAE). Negative results retained; no predictive superiority claim.
- Mendeley eight-panel archive (DOI 10.17632/y4wjtntxr8.1) was located but inaccessible; absent RawData/ProcessedData comparison, no claims from it. No Qatar data. Source names, hashes and processing rules in public source manifest.
- Original mathematical model remains intentionally simple; positive-radius global optimization, general singular-modal solver, calibrated uncertainty and calibrated country-transfer validation remain open.

Independent replay: 106 all-row upper witnesses, 55 directed and 51 rational LP-dual face obstructions (433 supporting dual witnesses); 79 physical minimax certificates over 42,469 row uses. The six Swiss anomalies remain in primary data; the separate screen is explicitly exploratory.

## Reproduce
Original third-party files must be obtained independently under provider terms. See `source_evidence/R05_SOURCE_PUBLIC.json` and prior R04 source manifest. Verify hashes. No raw records or private per-curve derivative are posted. Public code and machine-readable aggregate case records are CC0 for original contributions only; source terms preserved.

    python -m pip install -r requirements.txt
    python src/download_pv.py
    python src/download_r04_swiss.py
    python src/check_r05_sources.py
    python src/r05_run_faces.py
    python src/r05_external.py
    python src/r05_r04_comparisons.py
    python src/check_r05.py
    python src/check_r05_physical.py
    python src/r05_country_stress.py
    python src/make_r05_release_data.py
    python -m unittest discover -s tests -v
    node tests/test_app.js
    node tests/test_app_r03.js
    node tests/test_r04_app.js
    node tests/test_r05_app.js

The last generator writes paper tables and figures; the private publication package contains those LaTeX sources and PDF. Public app and data are offline exact case displays, not an online generic solver. Original R04 source replay can be repeated with `python src/check_r04_joint.py`. See `results/r05_summary.json`, `results/r05_case_library.json`, and `PROTOCOL_R05_PUBLIC.md`. Use release commit for immutable citation; cite data providers and distinguish the parent result from R05.
