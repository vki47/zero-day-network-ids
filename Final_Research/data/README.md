# Retained research data

- `raw/NF-UNSW-NB15-v3.zip`: official source archive. The expanded CSV is restored by `src/fetch_dataset.py`, or automatically when the full audit/split-sensitivity scripts need it. Its bytes were verified against both the archive member and the recorded SHA-256 before cleanup.
- `external/`: official NF-ToN-IoT and NF-CSE-CIC-IDS2018 archives used for common-feature tabular transfer.
- `benchmark_flows.csv.gz`: retained model-view rows used by the original experiment and revision baselines.
- `selected_flows.csv.gz`, split/exclusion manifests, counts and audit JSON files: evidence supporting the window selection and leakage exclusions.

Acquisition information, hashes and reuse terms remain in the research manifests and documentation. Removing the expanded duplicate does not change the retained dataset archive or processed experiment inputs.
