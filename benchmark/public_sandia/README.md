# Public frozen Sandia certificate inputs
These are the two exact **derived** mathematical R07 certificate archives used in the R09 paper (48 primary + 8 alternate-reference cases), released here for direct reproducibility without the private project archive. They contain rational affine families, modes, witnesses and branch proof nodes; no raw waveform archives, module identifiers, measurement paths, or private row-level ledgers. The files are stored in base64 chunks of the original gzip bytes for transport. `manifest.json` records SHA-256 of every chunk and original archive. The decoder checks all hashes and byte sizes. `python benchmark/replay_public.py` independently replays every certificate using exact arithmetic, with no SciPy or source download.

Source attribution: B. Byford, J. Braid, M. Theristis, C. Robinson, W. Snyder, K. Santistevan, N. Jost, B. King, *Photovoltaic Module Current-Voltage and Electroluminescence Image Data (PV-IV-EL)*, Sandia National Laboratories, OEDI. DOI [10.11578/3818365](https://doi.org/10.11578/3818365); [publisher dataset](https://data.openei.org/submissions/8378), [Sandia license record](https://www.sandia.gov/research/datasets/details/photovoltaic-module-current-voltage-and-electroluminescence-image-data-pv-i-2025-04-08/), Attribution (CC BY). [CC BY 4.0 terms](https://creativecommons.org/licenses/by/4.0/). The source is transformed by the R07 protocol into rounded rational endpoint constraints and exact optimization proof records. Retain attribution on redistribution. No endorsement by the provider is implied. Original software and wholly synthetic examples are CC0; **this derived dataset is separately attributed under CC BY 4.0**, not relicensed as CC0.

From repo root:
```sh
python benchmark/replay_public.py --extract /tmp/ffls-sandia
python -m pip install -r benchmark/requirements.txt
python benchmark/benchmark_run.py --r07-results /tmp/ffls-sandia
```
Run in a copy to avoid overwriting recorded local timing results. This reproduces the 56 frozen optimization scopes from their exact program inputs, not the raw curve preprocessing or refits. Raw electrical source data may be fetched from OEDI; the R07 reconstruction scripts and original hashes remain in the repository. Other earlier datasets retain their own provider rights; see the earlier protocols.
