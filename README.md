# Detecting Unseen Network Intrusions Across Time and Networks

[![Software license: MIT](https://img.shields.io/badge/Software%20license-MIT-yellow.svg)](LICENSE)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25791171.svg)](https://doi.org/10.5281/zenodo.25791171)

**[Vignesh Suresh (@vki47)](https://github.com/vki47)** and **[Rithish Kumaran J (@rk47bg-svg)](https://github.com/rk47bg-svg)** · Research manuscript · [v2.0.0](Final_Research/VERSION2.md)

[Read the preprint PDF](preprint/Detecting_Unseen_Network_Intrusions_Preprint.pdf) · [Preprint source](preprint/main.tex) · [Plain-language guide](Final_Research/paper/Study/Defense_Guide.md) · [Verify the evidence](Final_Research/VERSION2.md)

Can a detector recognize attack families it never saw in training? Can it reuse its alarm threshold on another network? We compare three detectors using University of Queensland NetFlow V3 data. A held-out category is a proxy for an unfamiliar attack. These tests do not establish discovery of unknown vulnerabilities.
## Research status

The manuscript is prepared for arXiv submission. No arXiv identifier has been assigned yet.

* Publication status: [Open-access preprint published on Zenodo on 30 December 2026](https://zenodo.org/records/25791171). It has not been peer reviewed.
* Version: 2.0.0
* Reproducibility: The manuscript, verification code and aggregate evidence are maintained in this repository. The manuscript and curated verification package are available together in the Zenodo record.
* Independent validation: External replication is still pending.
* Archive identifier (version 2.0.0): [10.5281/zenodo.25791171](https://doi.org/10.5281/zenodo.25791171). All versions: [10.5281/zenodo.25791170](https://doi.org/10.5281/zenodo.25791170).

The authors welcome technical feedback, methodological suggestions, and independent attempts to reproduce the reported results. Future revisions and corrections will be reflected in subsequent versions of this repository.
## Results from a later UNSW recording

Across four supported categories, 8,842 attack flows and 80,506 benign flows entered the one-minute comparison. Recall is averaged equally over the four withheld families and three seeds. Each family came from only four source addresses.

| Detector | Held-out recall | False-positive rate |
| --- | ---: | ---: |
| E-GraphSAGE | 100% | 2.52% |
| Deep autoencoder | 100% | 0.78% |
| Isolation Forest | 5.56% | 1.07% |

## Why the test design matters

On a fresh BoT-IoT sample, Isolation Forest caught 93.65% of attack flows but averaged only 19.75% across minutes containing attacks. Just six five-minute intervals contained attacks. Omitting one interval at a time left pooled recall between 0.84% and 95.76%.

A graph trained on ToN-IoT detected no attacks on the later UNSW binary test with its original cutoff. A cutoff set on separate earlier benign UNSW flows raised mean recall to 83.99% with 1.77% false positives. The individual seeds varied substantially.

## Reproduction

Use Python 3.14 from the `Final_Research` directory of this checkout or the extracted Zenodo verification package. [Download the paper and verification ZIP from Zenodo](https://doi.org/10.5281/zenodo.25791171). The original frozen v2.0.0 verification ZIP remains available in the [GitHub release](https://github.com/vki47/zero-day-network-ids/releases/tag/v2.0.0).

```sh
python -m pip install -r requirements-review.txt
python -B verify_v2.py
```

The archive contains aggregate evidence, code and supporting studies. Raw traffic, per-flow predictions and model binaries are excluded. Independent replication remains pending. The [UQ catalog](https://staff.itee.uq.edu.au/marius/NIDS_datasets/) gives dataset access and terms.

This edition reuses the frozen v1.2.0 experiments. See [earlier versions](Final_Research/paper/README.md), [analysis plan](Final_Research/configs/extension_plan.md) and [full replay instructions](Final_Research/TRANSFER.md). No journal has been selected or submission made.

## Cite and reuse

If you use the research, cite the authors, manuscript title and precise research version. See [CITATION.cff](CITATION.cff) for machine-readable citation metadata and [CHANGELOG.md](CHANGELOG.md) for version history.

> V. Suresh and R. Kumaran J, "Detecting Unseen Network Intrusions Across Time and Networks," version 2.0.0, Zenodo, Dec. 30, 2026, doi: [10.5281/zenodo.25791171](https://doi.org/10.5281/zenodo.25791171).

This is a mixed-license project: the authors have approved [MIT](LICENSE) for their original software and [CC BY 4.0](LICENSE-PAPER.md) for their original manuscript and research documentation. Third-party material and data-derived evidence are subject to their applicable rights. See [license scope](LICENSING.md), [data rights](DATA_LICENSE.md) and [third-party notices](THIRD_PARTY_NOTICES.md). Confirm any remaining third-party and data permissions before the new public release.

See the [publication checklist](PUBLICATION_CHECKLIST.md) for remaining release-readiness and archival steps.
