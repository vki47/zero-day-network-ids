# Zero-day network IDS research

## Sharing on GitHub

The Git repository contains code, paper files, configurations, small result tables and verification documentation. Large datasets, checkpoints and per-flow predictions are intentionally excluded by `.gitignore` and remain on the local computer.

A fresh clone needs the matching verification artifacts before checkpoint replay or full verification can run. Those artifacts should be distributed as a versioned GitHub Release attachment; that release package has not been published yet. The local-only `Archives/`, `case_study/` and presentation source folders below are also excluded from Git.

## Start here

- [Current IEEE paper](Final_Research/paper/Revision_20261208/Revised_IEEE_Paper.pdf)
- [Revision findings, verification and remaining limitations](Final_Research/docs/REVISION_20261208.md)
- [Cleanup record](Final_Research/docs/CLEANUP_20261208.md)

## Folder guide

| Folder | Contents |
| --- | --- |
| `Final_Research/` | Research code, configurations, datasets, checkpoints, results and papers. Existing research paths are preserved. |
| `Presentations/Research_20261027/` | Research presentation. |
| `Presentations/Legacy_Updated/` | Earlier updated presentation. |
| `Presentations/Sources/` | Retained presentation source scripts and unique input assets. |
| `Archives/Colab_20261015/` | Historical Colab starter notebook. The old Colab ZIP was already absent when cleanup was executed. |
| `case_study/` | Separate student-performance case study; its deliverables are preserved. |

## Research files

The latest paper and its LaTeX/Markdown sources are in `Final_Research/paper/Revision_20261208/`. Earlier papers remain in their original locations for comparison. The revision's measurements and verification reports are in `Final_Research/results/revision_20261208/`.

Original checkpoints remain in `Final_Research/models/`. Revision benign detectors use one shared checkpoint per detector and seed, with their family-specific scores retained separately. No distinct fitted model or experimental score file was discarded.

Official dataset ZIPs are retained. The expanded UNSW CSV was removed after proving it matches the ZIP member byte-for-byte. Full audits automatically restore it when required; replay and most verification use the retained processed data. To extract it manually, run `./run_python.ps1 src/fetch_dataset.py` from `Final_Research/`.

Use `Final_Research/reproduce_revision.ps1` for the current revision and `Final_Research/reproduce.ps1` for the original experiment. The older package manifests describe historical snapshots. The current revision manifest is `Final_Research/paper/Revision_20261208/Revision_Manifest.json`.
