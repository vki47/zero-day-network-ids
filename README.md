# Machine Learning for Unseen Network Intrusions

## Current manuscript v1.2.0

[Read the combined study](Final_Research/paper/Extended/Extended_Study.pdf) | [Defense guide](Final_Research/paper/Extended/Defense_Guide.md) | [Verification](Final_Research/TRANSFER.md) | [Release](https://github.com/vki47/zero-day-network-ids/releases/tag/v1.2.0)

The new study compares all three methods on withheld families and separates score ranking from alarm decisions on other networks. It includes both earlier studies below. Independent replication is pending.

## Time and window sensitivity · v1.1.0

[Read the supplement](Final_Research/paper/Time/Time_Study.pdf) | [Check the numbers](Final_Research/TIME.md) | [Download the release](https://github.com/vki47/zero-day-network-ids/releases/tag/v1.1.0)

The later UNSW sample includes 8,842 attacks in the four supported families. Mean held-out recall was 100% for E-GraphSAGE, 100% for the autoencoder and 5.56% for Isolation Forest. Corresponding false-positive rates were 2.52%, 0.78% and 1.07%. The supplement also tests source address separation, longer windows and the influence of busy minutes.

## Original experiment · v1.0.0

**Benchmark shortcuts and cross-dataset generalization**

Vignesh Suresh and Rithish Kumaran J · Research draft · [v1.0.0 release](https://github.com/vki47/zero-day-network-ids/releases/tag/v1.0.0)

[Read the paper](Final_Research/paper/Combined/Combined_Study.pdf) · [Plain-language guide](Final_Research/paper/Combined/Defense_Guide.pdf) · [Verify the results](Final_Research/paper/Combined/README.md) · [LaTeX source](Final_Research/paper/Combined/Combined_Study.tex)

We tested whether detectors recognize attack families withheld during training and whether their alarm cutoffs still work on other traffic. A family is a dataset category. This experiment makes no claim about discovering new software vulnerabilities.

## Main findings

On the UNSW primary test, E-GraphSAGE and the autoencoder detected every withheld attack in the four supported families. Each family occurred in only three test minutes. A one-feature rule on minimum packet time-to-live matched that recall with no observed false alarms. After removing both packet TTL fields and retraining, E-GraphSAGE retained perfect recall.

The same source-calibrated decision rules behaved differently on other captures. Each cell below shows **attack recall / benign false-positive rate**, in percent. Higher recall and lower false-positive rates are desirable.

| V3 target | E-GraphSAGE | Deep autoencoder | Isolation Forest |
| --- | ---: | ---: | ---: |
| BoT-IoT | 0.00 / 0.82 | 100 / 100 | 85.88 / 23.45 |
| ToN-IoT | 13.55 / 3.73 | 100 / 100 | 1.50 / 17.04 |
| CSE-CIC-IDS2018 | 75.15 / 14.02 | 100 / 100 | 0.24 / 3.73 |

These are means across three seeds after pooling three disjoint samples per capture. The external task measures all retained attacks. It differs from within-source held-out-family recall. The analysis covers 2,958,712 retained flows across 817 minutes. [Counts, uncertainty and sample exclusions](Final_Research/results/combined/)

## Check the release

With Python 3.10 or later, from the repository root run

```sh
python -B Final_Research/verify_release.py
```

The [standalone verification ZIP](https://github.com/vki47/zero-day-network-ids/releases/download/v1.0.0/NetFlow-verification-v1.0.0.zip) has the same checker at its root. No packages or network access are required for the default check. The [reproduction guide](Final_Research/paper/Combined/README.md) covers bootstrap recalculation, rebuilding the PDFs and regenerating experimental results.

## Research record

- [Analysis plan](Final_Research/configs/combined_protocol.md) and [version history](Final_Research/paper/README.md)
- [Source code](Final_Research/src/) and [dependencies](Final_Research/requirements.txt)
- [Release notes and limitations](Final_Research/RELEASE.md)

Raw traffic, per-flow predictions, model binaries and private review packages are excluded. The [University of Queensland catalog](https://staff.itee.uq.edu.au/marius/NIDS_datasets/) supplies the original datasets and applicable terms. Independent replication remains pending.
