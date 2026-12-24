# Resilient Observation Certificates for Finite Fully Fuzzy Linear Systems
R02 (2026-12-25) · conference research prototype. **Not a claim of field-calibrated FFLS physical validation.** R01 remains available in commit 109ddb7406f269f2a96b2fe5fb7fae3d65da21f9.

## Purpose and method
Given a complete finite candidate list, declared closed scalar intervals and decision labels, certify a minimum-cost channel subset. For every cross-label pair require r=2t+s+1 disjoint selected coordinates, where s reported erasures and t arbitrary corrupted channels are allowed. This is a conditional interval adaptation of classical distance and test-multicover logic; no claim of inventing set cover or coding theory. The Python solver handles asymmetric candidate-specific intervals; the browser solver accepts symmetric heterogeneous channel half-widths. The strict uniform tolerance is the minimum r-th largest half-gap, and equality fails. Candidate completeness and physically valid observation intervals are inputs.

## Reproduction
Python 3.10+; the core algebra uses exact fractions. Measured replay uses NumPy/Pandas/OpenPyXL and independent SciPy MILP, figures use Matplotlib.

    python -m pip install -r requirements.txt
    python src/download_ev.py
    python src/finite_audit.py
    python src/robust_audit.py
    python src/ev_replay.py
    python src/check_ev.py
    python src/make_app_data.py
    python src/make_figures.py
    python -m unittest discover -s tests -v
    node tests/test_app.js

Live app: https://shaikhamalkawi-ux.github.io/ffls-finite-observation-certificates/app/ . Open app/index.html locally for offline use (BigInt browser). It handles decision labels, reported erasures, arbitrary corruption budgets and aggregate measured-session replay. No user inputs are transmitted by the static application.
 
## R02 evidence
- Parent reserve (5 exact solutions) and PV–BESS–EV (2) retain the original numbers. With no faults, strict all-channel half-error limits are 20/81 and 7/20. One erasure reduces them to 5/27 and 7/30. One arbitrary corrupted channel makes reserve infeasible at zero error; PV–BESS–EV requires a half-error strictly below 1/10.
- External measured source: DESL–EPFL, Level-3 EV charging dataset, southwestern Switzerland, 12 Apr 2022–4 Jul 2023. 1,878 sessions; 992 train / 886 chronological holdout; 42 observed weeks (within 65 calendar weeks), 20 nontrivial holdout groups. Source labels are measured-session control status; not FFLS identities. Five post-session recorded fields; declared stress scales, not known sensor error tolerances. Full scope at primary stress: identity 22,334/22,336 pairs and 18/20 weeks; one erasure 22,322/22,336 pairs but 11/20 weeks. Decision target 20/20 and 15/20 weeks. One corruption gives 4/20 and 5/20. Historical class-box transfer to new sessions exposes wrong unique labels, not just ambiguity.
- 13 Python unit tests; 4,800 R01 interval comparisons, 100 R01 weighted comparisons, 1,080 R02 discrete received-word contracts, 300 randomized R02 MILP comparisons, and 246 measured-week weighted MILP objective comparisons. Direct interval endpoint check of 52,352 identity and 18,987 cross-label pairs. Greedy was strictly costlier in 44 of 151 feasible measured configurations. Full details: PROTOCOL_R02.md and results/*.csv.
- We compare fixed training-selected scope with adaptive per-week oracle and all five channels, not a prospective prediction model. The observations are correlated summaries; a shared failure domain requires a separate group-fault contract.

## Source and citation
Parent Malkawi et al., *Verified Cardinality of Fully Fuzzy Linear Systems: A Certified Diagnostic Framework for Finite and Underdetermined Engineering Benchmarks*, IEEE Access 14 (2026), 163584–163603, DOI: https://doi.org/10.1109/ACCESS.2026.3742651 . Parent repo https://github.com/shaikhamalkawi-ux/ffls-verified-cardinality . Retained exact candidate values checked against the parent direct-substitution script; completeness inherited from the parent certificate, not from substitution. Parent archive: https://doi.org/10.5281/zenodo.22166445 .
External source: https://github.com/DESL-EPFL/Level-3-EV-charging-dataset , commit 680bc3bb751f86a47db32a5641f09dcfa079caae, Session_data.xlsx, blob fbbb7f41a8a693f2be4e21cdbd5bd46f4c6f078f; SHA-256 b886943bf86520f24f5a53870886c4c43709d265cbebdd65e1345321e22cc192. Download the original from its pinned URL with the script; no raw third-party records are redistributed here. Source repository carries the MIT license; original dataset/source attribution remains DESL–EPFL.
New original code CC0 1.0; parent and external source rights retained. Cite the parent for original finite-set completeness, DESL–EPFL for the data, and this repository version for the new certificate algorithms/results.

## Limits and status
Finite candidate catalogue, Cartesian interval contract, declared coordinate fault budgets. The empirical catalogue is historical and post-session; no proof of physically measured FFLS solution sets, calibrated sensor widths, unseen-session prediction, probability of failure, or cross-site performance. The paper is a research manuscript pending authorship and final scientific review; no conference acceptance is implied.
