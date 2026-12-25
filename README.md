# Globally certified endpoint repair of dependence-preserving fuzzy linear systems (R06)

**R06 — 25 December 2026.** Research software, author list pending. [Parent IEEE Access article](https://doi.org/10.1109/ACCESS.2026.3742651) · [Ghassan Malkawi — Application](https://shaikhamalkawi-ux.github.io/ffls-finite-observation-certificates/app/). R05 is preserved in README_R05.md and Git history.

## Results
- 106 inherited and four new scopes: 110 globally certified positive endpoint radii; 10,178 rational LP nodes. Independent proof-tree replay verified every node and direct all-row corners for all 110 cases. 60 inherited lower bounds and 61 attainable upper bounds strictly improved.
- Eight independent module records, 8 million raw records, 1,525 processed curve samples and 31 technical sweeps. Mendeley Data DOI 10.17632/y4wjtntxr8.1 (CC BY 4.0, M. V. Herrera Dederlé). Aged-voltage reconstruction is heuristic; 14,246 uncertain current tokens are excluded, outside selected windows. The new module's raw bin-median differs from reported MPP by 0.224 W.
- Four exact new radii (aged reported/raw 0.1773/0.1817 W; mixed reported/raw 1.0915/1.2051 W). 32 frozen fits, 128 held-module predictions. Modal has best median aged and mixed LOMO errors; prediction superiority is not established.
- No causal aging inference, metrological calibration, arbitrary-dimensional performance, singular-modal global optimization, or claim of accepted publication.

## Reproduce
Install requirements.txt. Obtain source archives independently from their cited providers and check hashes in source_evidence/R05_SOURCE_PUBLIC.json, R04_SWISS_SOURCE_MANIFEST.json, R06_SOURCE_PUBLIC.json. The original raw archives are not redistributed. Place them in data/ as indicated. Run:
    python src/r06_mendeley.py
    python src/check_r06_source.py
    python src/r06_global.py new
    python src/r06_global.py inherited
    python src/r06_resume.py
    python src/r06_transfer.py
    python src/check_r06.py
    python -m unittest discover -s tests -p 'test_*.py'
    node tests/test_r06_app.js
    python src/make_r06_release.py
The inherited run has 1,500-node/45-s caps per scope, then resumes up to 14,000 nodes/180 s per unresolved scope. Runtime differs by machine; never label incomplete trees as exact. The saved complete rational certificates are independently checkable using the persisted families without raw files via verify_tree in src/r06_global.py; check_r06.py additionally reconstructs source families and all-row corner witnesses. The proof-tree archives are derived hull constraints and rational proof data, not distributed raw curve records. Repository application presents recorded certificates offline; it is not a generic online optimizer. Original rights retained; CC0 applies to original code only. Source, methods and limitations are in PROTOCOL_R06_PUBLIC.md.
