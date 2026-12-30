# Research data and reuse

The four underlying NetFlow V3 datasets are third-party research data distributed by the University of Queensland. Neither the repository's MIT license nor the manuscript's CC BY 4.0 notice relicenses those datasets or overrides their terms.

| Dataset | Official source record |
| --- | --- |
| NF-UNSW-NB15-v3 | [UQ record](https://rdm.uq.edu.au/files/abd2f5d8-e268-4ff0-84fb-f2f7b3ca3e8f) |
| NF-BoT-IoT-v3 | [UQ record](https://rdm.uq.edu.au/files/db0187cc-1f78-4215-8e34-303364498866) |
| NF-ToN-IoT-v3 | [UQ record](https://rdm.uq.edu.au/files/343e2e8c-6e6e-4a0c-813d-a46acea1b7f4) |
| NF-CSE-CIC-IDS2018-v3 | [UQ record](https://rdm.uq.edu.au/files/4ac221b1-6bd6-42b1-bdf7-03f4fc7efb22) |

Dataset catalog: https://staff.itee.uq.edu.au/marius/NIDS_datasets/.

The recorded acquisition manifest for NF-UNSW-NB15-v3 identifies its terms as "Permitted Re-Use with Commercial Use Restriction"; see [data/manifest.json](Final_Research/data/manifest.json). Check the authoritative record and its current terms for each of the four datasets before acquiring, reusing or redistributing it. Do not assume that one dataset's terms apply to the others.

Original author-generated aggregate evidence (counts, evaluation tables, model-performance summaries and diagnostic statistics) is intended for sharing under CC BY 4.0 **only to the extent that the authors hold the rights to grant that license and underlying dataset terms permit this**. Reuse rights in these aggregates have not been independently cleared for unrestricted commercial reuse. Where rights are uncertain, seek permission; no additional permission is granted over the underlying third-party data. See [LICENSE-PAPER.md](LICENSE-PAPER.md) and [LICENSING.md](LICENSING.md).

The curated `NetFlow-verification-v2.0.0.zip` intentionally excludes original traffic archives, flow-level records, per-flow predictions and trained model binaries. Raw-data reruns require acquiring the original source datasets separately under their respective terms. Source identifiers, checksums and aggregate counts assist verification without redistributing raw data.

See [data documentation](Final_Research/data/README.md), [reproduction instructions](Final_Research/TRANSFER.md) and [verification scope](Final_Research/VERSION2.md).
