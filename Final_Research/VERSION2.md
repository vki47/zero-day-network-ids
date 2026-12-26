# Research edition v2.0.0

[Read the paper](paper/Study/Manuscript.pdf) · [Study guide](paper/Study/Defense_Guide.md) · [Editable LaTeX](paper/Study/Manuscript.tex)

The study compares E-GraphSAGE, a deep autoencoder and Isolation Forest on attack categories withheld from training. The external tests measure binary transfer across networks. Neither design demonstrates discovery of unknown vulnerabilities.

This venue-neutral revision uses the frozen v1.2.0 evidence. It adds a six-row comparison of uncertainty and omitted time bins, illustrates the number of false alarms behind two graph fits, updates the references and identifies the four dataset records. No new models were trained for v2. This is a research draft. No journal has been selected. Independent reproduction remains pending.

## Verify the release

From this folder or the root of the extracted verification ZIP, use Python 3.14 in a fresh environment with assertions enabled.

```sh
python -m pip install -r requirements-review.txt
python -B verify_v2.py
```

The checker runs offline after installation. It verifies the file digests, the v1.2.0 aggregate checks, five inherited table bodies, six interval comparisons, the reverse-transfer example and reference links within the LaTeX. It cannot validate the original labels, all prose or the scientific interpretation. Check the ZIP against the separate asset checksum list before extraction. The manifest inside the ZIP covers the extracted files.

## Find the evidence

| Question | Evidence |
| --- | --- |
| Which families and windows were eligible? | [Plan](configs/extension_plan.md), [initial counts](results/time/original_support.csv), [later tests](results/time/source_summary.csv) |
| Does one interval dominate? | [Flow and minute rates, uncertainty and omission ranges](results/time/weighting.csv) |
| Does changing the cutoff help? | [Transfer summaries](results/transfer/summary.csv), [reverse decisions by seed](results/transfer/ton_local.csv) |
| Why did the autoencoder raise so many alarms? | [Score distributions](results/transfer/score_quantiles.csv), [residuals](results/transfer/residuals.csv), [unit checks](results/transfer/unit_checks.csv) |

To rebuild the paper, use a disposable copy and run `tectonic Manuscript.tex` inside `paper/Study`. Tectonic may fetch TeX packages. A rebuilt PDF can differ in binary metadata. To repeat model training start with [the reproduction instructions](TRANSFER.md) and the linked earlier stages. The ZIP omits raw records, per-flow scores and model binaries. The older manuscripts are preserved as supporting material. Each version describes the same research project.

Maintainers can recreate the distribution with `python -B src/package_v2.py` from an untouched checkout. This writes the archive and its asset checksum list to the sibling Release_Packages folder.
