# Verification for v1.2.0

Read [the paper](paper/Extended/Extended_Study.pdf) and [defense guide](paper/Extended/Defense_Guide.md). From Final_Research or the extracted verification ZIP root use Python 3.14 with assertions enabled.

```sh
python -m pip install -r requirements-review.txt
python -B verify_extension.py 1.2.0
```

The offline check includes the prior release, time summaries, 216 transfer decisions, 126 rank summaries and residual totals. It checks aggregate arithmetic. Original scores and models are excluded.

For a smaller raw-data refit install requirements.txt and run `python src/extend_support.py replay PATH_TO_UNSW_V3_ZIP` using the original UQ archive. This compares the chronological one-minute fits in a temporary directory. This convenience route has not been independently verified.

For full reproduction follow [TIME.md](TIME.md) in a separate copy, then run in order.

```sh
python src/extend_transfer.py
python src/extend_diagnose.py
python src/extend_support.py
python src/extend_checks.py
python src/extend_transfer_tables.py
cd paper/Extended
tectonic Extended_Study.tex
```

[Summary](results/transfer/summary.csv) contains fractions and seed ranges. The fixed method uses the original Exploits omission. Reduced drops both packet TTL fields. Expanded is a post hoc BoT training sensitivity. Reverse uses ToN-IoT fits. Source and recal denote original and target cutoffs. The cal_benign column counts available target benign examples even under the unchanged source policy. Recall at one is a test ROC diagnostic. Original operational decisions do not use this test statistic. See unit_checks, score_quantiles, feature_shift and residuals in results/transfer. No independent replication or journal review is claimed.