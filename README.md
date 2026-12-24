# From Cardinality to Identifiability: Certified Observation Selection for Finite Fully Fuzzy Linear Systems
Research prototype R01 (2026-12-25). Intended for IEEE IMACS 2027; no conference acceptance or field validation is implied.

## Purpose
Given a **complete, finite, distinct** list of FFLS solutions and a declared map to candidate scalar observations, find the minimum-cost set of observation channels that separates every candidate pair under closed, independent bounded errors. The original IEEE Access article establishes finite cardinality; this extension addresses what a subsequent observation could identify.

## Reproduce
Python 3.10+, no dependency installation:
```
python src/finite_audit.py
python -m unittest discover -s tests -v
```
Open `app/index.html` with a current browser (BigInt support). The browser uses exact rational arithmetic, accepts custom candidate predictions and costs, and exports a JSON certificate. It does not prove the finite list complete. No user data is transmitted by the static app.

## Pilot results
* Published reserve example: five candidate envelopes, all seven retained benchmark envelopes across both finite examples pass an independent endpoint min–max substitution. All ten reserve pairs are inseparable using modal coordinates alone. At uniform half-error 1/5, two endpoint-coordinate observations distinguish all five; best uniform error threshold with two channels is 20/81 (strict).
* Published PV–BESS–EV example: two candidates, no modal distinction; one observation of x1 lower endpoint distinguishes them for half-error strictly below 7/20.
* These are exact, dimensionless/model-coordinate benchmark thresholds, **not** verified instrument limits or newly measured field performance. The channel semantics and errors require external engineering calibration before physical use.

## Source and citation
Original benchmark solutions: Malkawi et al., *Verified Cardinality of Fully Fuzzy Linear Systems: A Certified Diagnostic Framework for Finite and Underdetermined Engineering Benchmarks*, IEEE Access 14 (2026), 163584–163603, DOI: 10.1109/ACCESS.2026.3742651. Public parent repo: https://github.com/shaikhamalkawi-ux/ffls-verified-cardinality ; archived record declared by parent repo: https://doi.org/10.5281/zenodo.22166445. Numerical values checked against `supplementary/code/exact_direct_substitution_checks.py`, parent repository tree SHA ab16afb82cc890c33e74b4cd391adcd4c5bd249b. Reimplemented calculations; no third-party raw data redistributed.

The newly written source code is released under CC0 1.0; original article, benchmark provenance, and third-party works retain their applicable rights. Cite the parent paper for the finite candidate completeness claim and cite the version of this repository for the new observation-selection calculations.

## Limitations
Fixed candidate lists only; no extrapolation to continuum branches, no probabilistic noise model, no guarantee of physically observable endpoint summaries, no dependence/correlation model. Enumerative search is exponential in channel count. R01 is a pilot, not a submission-ready conference manuscript.
