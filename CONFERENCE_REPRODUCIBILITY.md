# Conference reproducibility record — fixed-modal finite FFLS

This record replaces the separate submission supplement; the conference manuscript remains the primary scientific document. It points to the previously archived R07 results and original code. No new model fits, raw measurement files, author metadata, or private row ledgers have been added.

## Public R09.1 update

The 56 archived R07 mathematical input/proof records are now public under source attribution (CC BY); the complete 126 rational certificates can be checked with `python benchmark/replay_public.py` without access to the private Drive archive. See [public Sandia release](benchmark/public_sandia/README.md). This is a packaging and reuse update, not a new set of measurement experiments. The previously pinned manuscript and R07 record are unchanged.

## Reproduction of the reported evidence

Use the immutable [R07 scientific snapshot](https://github.com/shaikhamalkawi-ux/ffls-finite-observation-certificates/tree/373f1885d17fe040d47154a059c882f9401906cf) and [protocol](https://github.com/shaikhamalkawi-ux/ffls-finite-observation-certificates/blob/373f1885d17fe040d47154a059c882f9401906cf/PROTOCOL_R07.md). Obtain the four electrical inputs from [Sandia PV-IV-EL (OEDI)](https://data.openei.org/submissions/8378), DOI 10.11578/3818365, CC BY 4.0; use the source fingerprints in the repository. Original project software is CC0. The EL images are not used.

```sh
python -m pip install -r requirements.txt
python src/r07_sandia.py
python src/r07_ffls.py
python src/r07_reference_sensitivity.py
python src/check_r07.py
python src/check_r07_sensitivity.py
python src/check_r07_fits.py
python src/make_r07_release.py
node tests/test_r07_app.js
```

The [aggregate public results](https://github.com/shaikhamalkawi-ux/ffls-finite-observation-certificates/blob/373f1885d17fe040d47154a059c882f9401906cf/results/r07_public_summary.json) retain 48 primary repair cases, eight alternate-reference cases, 24 stability comparisons and 20 prediction metric groups; the original scripts regenerate the exact trees and row-level checks from the source data. For scope-specific earlier evidence, see [R06 protocol](https://github.com/shaikhamalkawi-ux/ffls-finite-observation-certificates/blob/373f1885d17fe040d47154a059c882f9401906cf/PROTOCOL_R06_PUBLIC.md). Earlier 110 primary exact scenarios are inherited results, not repeated new experiments.

## Measurement and interpretation boundary
- 616 metadata rows, 613 distinct current paths, 438 references, 438 physical modules; 3 duplicate paths agree on modeled fields. Of the 613 distinct current curves, 139 equal-date measurements remain in the electrical audit and 474 later curves from 322 modules enter the prediction cohort.
- Current/reference waveform rows: 2,461,448/1,734,335; they are technical observations. Both electrical endpoints observed in 421/613 and 203/438 traces, respectively; missing endpoints are unassessed.
- Five held-module fold (curve, module) counts: (102,65), (88,61), (105,71), (95,64), (84,61). Family-out units are physical devices in eligible anonymized families (21 groups). All reported comparisons are retrospective.
- Peak extraction: first forward segment from the global voltage minimum to the subsequent voltage maximum; maximize V×I over finite first-quadrant points. The full-curve maximum is a separately recertified sensitivity, not an established correction.
- Powers are rounded half-even to 0.001 W for rational construction; this is not instrument precision. Ratio and W objectives are separate. The primary raw and reported outcomes share reference input support; alternative reference decoding changes support and needs a new certificate.
- Nonnegative-envelope witnesses are separate from exact measured endpoint agreement. A fixed modal solution and nonnegative widths are required. No calibration, causal aging, or uniform prediction-accuracy claim.

## Verification
R07 archive reports independent replay of 48 primary trees (288 rational LP nodes), eight alternative trees (60 nodes), 24 stability checks, 52 exact minimax fits, and 9,480 held-out predictions. These are overlapping scopes rather than independent samples. The underlying results and machine proofs were not altered by the conference editorial revision.
