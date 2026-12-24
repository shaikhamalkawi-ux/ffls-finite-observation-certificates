# Exact FFLS solvability and resilient observation certificates (R03)
**R03 — 2026-12-25.** Conference research code, not a safety-critical decision tool. Public implementation for the original IEEE Access finite-cardinality paper and the conference follow-up; R01/R02 remain in Git history. R02 code snapshot: https://github.com/shaikhamalkawi-ux/ffls-finite-observation-certificates/commit/139682d52af41ddaf078fe18dc159667d109568a.

## Main R03 contribution
R02 separates a known finite candidate list under declared interval and coordinate-fault budgets. R03 connects real measured coefficients and independently recorded output summaries to 2×2 FFLS using the parent endpoint/min-max triangular multiplication, and closes the model-feasibility gate first. For nonsingular modal 2×2 systems, rational active-corner branch enumeration and polyhedral feasibility classify zero, finite, or continuum solutions; singular modal systems are unresolved (not claimed infeasible). The solver handles endpoints of either sign and degenerate equality branches. A modeled endpoint-repair radius is computed by exact rational primal/dual LP verification or exact Fourier–Motzkin projection; alternative branch numerical LPs and direct substitution independently check results. The exact outward-gap lower bound and a physical nonnegative-support gate use monotonicity under interval inclusion. Partitioned group faults require 2t+s+1 disjoint groups, not scalar channels.

## Independent measured PV source
Lobato-Nostroza et al., Metrology 2023, 3, 347–364, https://doi.org/10.3390/metrology3040021. Repository https://github.com/gmarxcc/On-Site-Environmental-Electrical-Measurements-PV, file med.csv, pinned commit 4724f237bf3b750a7a046a667ef5508c2c95f666, blob 2d8db4ff56f4ca842a290ff04cce834eebbde856, SHA256 45170b9338a1afdb90112851776a704938a92de5b2803b9d2f0c8522905f8205. 4,065 original records, 13 complete days, 1,248 daylight rows in the prespecified fitting windows, source clock/day labels only. Real light, temperature and power data form A and b through nearest-rank summaries, with no measured voltage/current used as predictors. Lux is not irradiance; this is a physically motivated empirical response model, not a calibrated PVWatts implementation.

### Results: fail closed rather than invent solutions
- All 42 unmodified measured systems were exactly infeasible across 3 summary policies and 14 scopes; independent numerical LP tests confirmed all 378 active branches infeasible.
- Minimal endpoint discrepancy preserving modal equations: 41/42 repaired systems have a unique solution, one has a continuum. The minimum-width tie rule gives zero unknown endpoint width each time. For range summaries, median radius 5.469 W (range 3.821–10.910 W). No input record is modified.
- A subsequent training-only IQR spread-floor stress (halfwidths 0.12 and 0.035 W per normalized basis unit) gives genuine nondegenerate canonical fuzzy response coefficients, with 41 unique eligible sets and one continuum; range median radius 6.003 W. This is a model stress, not a sensor uncertainty estimate.
- Analytical outward-gap bound matches the exact branch optimum in all 84 repair cases. Nonnegative power support is impossible in 26/42 scopes per repair variant with fixed modal equations, even at arbitrary endpoint repair radius. This is a structural physical gate, not a measured negative power claim.
- Six heldout days, 35 evaluable finite prediction catalogues per variant (one continuum canonical prediction reported separately): no finite catalogue matched all heldout block summaries at any tested width up to 1 W. Singletons have no nontrivial separation certificate. Pooled modal row MAE 0.569 W versus OLS 0.595 W; preceding-day 0.620 vs 0.582 W. Row MAE is not fuzzy interval validity.
- Original R02 independent Swiss DESL–EPFL archive replay 1,878 sessions retained, but is not a station FFLS solution set.
- 21 Python tests (including parent Reserve 5/5, 784 corner checks, generated membership and 400 grouped receive contracts), 38 R02 JS checks, R03 group and data checks. Exact independently recomputed 170 repaired witnesses incl. canonical, 2 continuum midpoints; one full rational FM optimum cross-check. See results logs and CSVs.

## Reproduction
    python -m pip install -r requirements.txt
    python src/download_ev.py
    python src/download_pv.py
    python src/finite_audit.py
    python src/robust_audit.py
    python src/ev_replay.py
    python src/check_ev.py
    python src/make_app_data.py
    python src/pv_ffls.py
    python src/pv_repair.py
    python src/pv_fuzziness.py
    python src/check_r03.py
    python src/group_faults.py
    python src/make_r03_app_data.py
    python src/make_r03_figures.py
    python -m unittest discover -s tests -v
    node tests/test_app.js
    node tests/test_app_r03.js

Live app: https://shaikhamalkawi-ux.github.io/ffls-finite-observation-certificates/app/ . R03 selects measured scope, policy, original infeasible system, both repair modes, physical gate, exact rational inputs and outputs, heldout transfer, and group fault certificate. R02 scalar tool and recorded EV replay retained. The static R03 PV panel uses verified offline-computed case results; Python performs actual exact FFLS solving/repair. No data are uploaded by the app. Parent publication https://doi.org/10.1109/ACCESS.2026.3742651 and source https://github.com/shaikhamalkawi-ux/ffls-verified-cardinality. Original R02 methodology and attribution: README_R02.md and PROTOCOL_R02.md.

## Data and rights
Original code CC0 1.0. Source data are not reposted; download pinned originals and verify SHA; original source authors and rights are retained. Only derived summaries, modeled outputs, analysis and test logs are public. Cite the original dataset article, parent FFLS publication, and this code revision. Protocol R03A was locked before computation; R03B/C/D are explicitly outcome-triggered exploratory extensions. No physical coefficient truth, confidence coverage, generalization across plants, or conference acceptance is implied. Authorship and disclosure pending final user review.
