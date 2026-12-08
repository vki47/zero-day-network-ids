# How to interpret the completed benchmark

Start with `paper/Final_Draft.pdf`. It contains results from the actual NF-UNSW-NB15-v3 CSV. The original synthetic pilot is preserved in the older project folder and does not enter these result tables.

The main macro summary uses four families with at least 20 test examples: Exploits (97), Fuzzers (174), Generic (33) and Reconnaissance (42). Eight estimable families were executed with three seeds and five models. DoS, Backdoor, Shellcode and Worms remain exploratory because their primary-test support is very small. Analysis is not estimable in the frozen primary test. No empty denominator is converted to zero recall.

At the nominal 1% benign calibration target, primary-test mean unseen recall is 100% for E-GraphSAGE and AE, and 2.14% for IF. Observed FPR is 0.144%, 2.770% and 1.015%, respectively. These are conditional benchmark results, not deployment guarantees. Later E-GraphSAGE FPR is 11.04% at the same frozen thresholds, while its AP remains high. Rewiring matches graph recall, weakening an explanation based on the original endpoint relations.

Read `results/macro_supported_families.csv` for the principal average, `results/summary.csv` for every family and seed SD, and `results/metrics.csv` for all 720 operating-point rows. AP normally means all attacks against benign; `results/unseen_vs_benign_ap.csv` is specifically family-versus-benign AP. Do not substitute one for the other.

The 1,000-replicate window bootstrap is descriptive. Families occupy few test windows and some replicates contain no family examples. Degenerate perfect-recall intervals are not certainty; no independent-campaign coverage is established. Paired differences use matching window draws. Folds and seeds share test observations.

`results/scores/` contains development, calibration, primary-test and later scores. `models/` contains 120 detector checkpoints plus one shared transformer. `results/checkpoint_verification.json` records primary-test replay of all checkpoints; `results/analysis_verification.json` records independent metric arithmetic. `results/method_checks.json` records graph implementation checks. Training histories and full cost tables are saved.
