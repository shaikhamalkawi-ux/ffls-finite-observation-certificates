# Dependence-preserving FFLS support and observation certificates (R04)

**R04 — 2026-12-25.** Conference research code (draft, author list pending). Continuation of R03 and the parent paper [Verified Cardinality of Fully Fuzzy Linear Systems](https://doi.org/10.1109/ACCESS.2026.3742651). Original endpoint/min–max FFLS arithmetic remains distinct from the dependence-preserving joint-support extension. R03 methodology/results retained in README_R03.md and Git history.

## What changed in R04
- Two independent measurement campaigns: Mexico (Lobato-Nostroza et al., 2023, https://doi.org/10.3390/metrology3040021, 4,065 raw records, 1,248 selected) and SUPSI Switzerland ([IEA-PVPS Task 13 module validation dataset](https://pvpmc.sandia.gov/datasets/iea-pvps-task-13-module-validation-dataset/), 36,449 available raw records, 26,103 selected; July 2018–June 2019). No Qatar data. The Swiss archive was reused from the investigator's previous source recovery, independent of Mexico, not new measurement collection.
- 27 calibration scopes (13 Mexico days + pooled seven-day training; 12 Switzerland months + pooled six-month training). Scope counts include overlapping pooled scopes and retrospective test-period recalibration for diagnostics; not independent trials. Mean-modal, min–mean–max triangles are distinct from R03 median models.
- All 27 original Cartesian two-variable FFLS exactly infeasible. Two minimum-support variants per scope compare Cartesian independent coordinates with actual paired covariate rows. All 54 joint spans strictly narrower. Nonnegative-support possibility rises from 6/54 to 50/54, but is not observed solution validity. Exact lower and upper discrepancy bounds coincide for 38/54 joint variants; the other 16 are only brackets. For the crisp narrowest model 20/27 positive outward gaps certify joint exact-envelope infeasibility, and the seven zero-lower-bound cases remain unresolved. For the spread minimum 22/27 infeasible by this bound.
- Aligned row response and shared crisp coefficient contracts: 27 exact rational primal/dual minimax certificates. The Swiss pooled radius is 406.749 W. At frozen spread, 2,701/13,617 Swiss heldout rows and 234/576 Mexican heldout rows intersect the observed point. Neither dataset establishes metrological coverage; Swiss OLS has lower descriptive row MAE.
- Six selected Swiss records report Pm > Voc × Isc, a necessary-bound anomaly for a monotone first-quadrant I-V curve. Kept in primary results. Outcome-triggered sensitivity only removes these six, changes pooled Swiss minimax radius to 167.422 W; model discrepancy still material. No raw measurement altered.
- Exact independent replay: 54 bound/gate cases, 81,018 row-corner checks (overlapping scopes and variants), 27 minimax primal/dual witnesses and 48 heldout output rows. 25 Python tests, 38 original scalar and 28 grouped JS comparisons, 54 R04 case data checks. See logs and PROTOCOL_R04.md; initial design was fixed before solving, physical consistency sensitivity added after primary results.

## Sources and reproduction
The Swiss official site lists 12 monthly CSVs, and Annex 1 of IEA-PVPS T13-20:2020 documents the outdoor campaign. source_evidence/R04_SWISS_SOURCE_MANIFEST.json identifies original month filenames, official URLs, and exact SHA-256 hashes verified for the recovered archive. Use the original months from the source or a byte-matching archival copy. Run python src/download_r04_swiss.py to check each month hash; alternatively use the --local /path/to/official-monthly-files flag. Publisher updates or different bytes are not silently accepted. The archival ZIP itself matches 40cafe384c991d8f81bc9f05e2bccbb4922a58635a09d1834c9e71aaa81e2f6b; a re-created ZIP may differ in container metadata. Raw files not publicly reposted without verified terms, and no private Drive URLs are exposed. Imported Swiss measurements are not an indoor characterization matrix, an uncertainty reference or multiple independent modules.

    python -m pip install -r requirements.txt
    python src/download_pv.py
    python src/download_r04_swiss.py
    python src/r04_joint_support.py
    python src/r04_metrology_sensitivity.py
    python src/check_r04_joint.py
    python src/make_r04_app_data.py
    python src/make_r04_figures.py
    python -m unittest discover -s tests -v
    node tests/test_app.js
    node tests/test_app_r03.js
    node tests/test_r04_app.js

Prior R01/R02/R03 reproduction instructions: README_R03.md, README_R02.md and protocols. Code and derived summaries: CC0 for original code only; third-party source rights retained. Source data, sensor uncertainty, physical truth and prospective prediction are separate. Online application is a research tool using offline exact measured case results, not an online FFLS solver for arbitrary PV data. Visit https://shaikhamalkawi-ux.github.io/ffls-finite-observation-certificates/app/ .
