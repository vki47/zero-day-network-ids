# NF-UNSW-NB15-v3 data card

Source: University of Queensland open-access download, https://rdm.uq.edu.au/files/abd2f5d8-e268-4ff0-84fb-f2f7b3ca3e8f . Acquired 30 September 2026. The user-supplied CSV has the same SHA-256 as the independently downloaded official CSV: `4ebb97bd74412d566137d95a6fc3ffd8f374f1cf8cfe204d007848e7a668f9b5`.

The raw CSV remains unchanged under `data/raw/`. Its actual count is 2,365,424 rows and it has 53 input columns plus binary and multiclass labels. There are 2,237,731 benign and 127,693 attack flows. The website reports 127,639 attacks; its displayed Analysis, Backdoor and Shellcode counts also differ from the CSV labels. Treat the CSV audit as evidence, not a relabeling or correction to the underlying captures. `data/manifest.json` stores actual per-class counts.

Missing and infinite values occur in byte-rate fields. Full-column counts and inferred types are in `data/schema_audit.csv`. Absolute flow start/end timestamps are milliseconds since epoch and are used for grouping, not as model predictors. Provided feature descriptions are retained in the raw archive. The feature-description CSV has spacing and text issues in its IAT entries; do not infer unsupported units from those descriptions. IAT values are modeled as numeric summaries without asserting undocumented units.

The license displayed by UQRDM is Permitted Re-Use with Commercial Use Restriction. Its link is recorded in `data/manifest.json`. Public availability is not treated as permission for unrestricted commercial redistribution.

The subset selects complete windows across the original two capture dates and removes documented duplicates and overlapping intervals. It is actual benchmark traffic, not live production traffic or synthetic pilot traffic. Complete-window sampling followed by purging produces a benchmark-specific prevalence, not the full original prevalence. It can favor repeated lab traffic patterns and preserves some endpoint/campaign correlations. Results apply to the retained subset and fixed split, and cannot prove performance on contemporary production attacks.
