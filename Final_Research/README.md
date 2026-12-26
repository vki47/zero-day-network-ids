# Machine Learning for Unseen Network Intrusions

## Current manuscript v1.2.0

[Read the combined study](paper/Extended/Extended_Study.pdf) | [Defense guide](paper/Extended/Defense_Guide.md) | [Verification](TRANSFER.md) | [Release](https://github.com/vki47/zero-day-network-ids/releases/tag/v1.2.0)

The new study compares all three methods on withheld families and separates score ranking from alarm decisions on other networks. It includes both earlier studies below. Independent replication is pending.

## Time and window sensitivity · v1.1.0

[Read the supplement](paper/Time/Time_Study.pdf) | [Check the numbers](TIME.md) | [Download the release](https://github.com/vki47/zero-day-network-ids/releases/tag/v1.1.0)

The later UNSW sample includes 8,842 attacks in the four supported families. Mean held-out recall was 100% for E-GraphSAGE, 100% for the autoencoder and 5.56% for Isolation Forest. Corresponding false-positive rates were 2.52%, 0.78% and 1.07%. The supplement also tests source address separation, longer windows and the influence of busy minutes.

## Original experiment · v1.0.0

**Research snapshot v1.0.0** · [15-page manuscript](paper/Combined/Combined_Study.pdf) · [Five-page explanation](paper/Combined/Defense_Guide.pdf) · [Reproduction guide](paper/Combined/README.md)

Run `python -B verify_release.py` in this folder with Python 3.10 or later. The default check uses only the Python standard library. It reads the release manifest and aggregate evidence. It never downloads data, loads checkpoints or overwrites study results.

## What the release checks

- [Source counts](results/combined/source_counts.csv) cover three detectors, four families, three seeds, two periods and two feature sets.
- [External results](results/combined/external_means.csv) expose average recall, false positives, seed ranges and minute-bootstrap intervals. [Individual results](results/combined/external_by_seed.csv) include all 81 sample evaluations and 27 pooled rows.
- [Selection by class](results/combined/selection_by_class.csv) records which flows were excluded at minute boundaries. [Rank sums](results/combined/rank_sums.csv) support recomputing [AUROC](results/combined/ranking.csv) without exposing individual scores.
- [Protocol](configs/combined_protocol.md) and [checks](results/combined/checks.json) document the scope. The ranking analysis and class-specific audit are exploratory.

This is a research draft. The 15-page paper precedes the v1.0.0 packaging audit. Its references to retained raw data and fitted models describe the authors' local archive. Those files are excluded from distribution. The release includes code and aggregate evidence, subject to the repository's access settings. A successful check does not establish independent replication or validate claims about unseen vulnerabilities.

## Earlier experiments

Use [the version guide](paper/README.md) for the earlier studies. Historical instructions, including Word exports and visual comparisons with old drafts, apply to the pre-cleanup commit `09aa80b` in a separate checkout. The old study manifest continues to check 365 artifacts when the companion files are installed. Its original folder guide is preserved as `docs/README_20261208.md`.
