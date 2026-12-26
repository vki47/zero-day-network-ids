# Completed real-data research package

**Current revision (8 December 2026):** see `paper/Revision_20261208/Revised_IEEE_Paper.pdf`, `docs/REVISION_20261208.md`, and `results/revision_20261208/independent_verification.json`. The revision adds baselines, split sensitivity, graph-context diagnostics, oracle rolling calibration and two external datasets for common-feature tabular transfer. Older papers and package manifests below remain historical snapshots.

**Folder cleanup:** dataset ZIPs and all distinct models/scores are retained. Expanded raw CSV data restores automatically for full audits; revision benign checkpoints are shared across family evaluations. See `docs/CLEANUP_20261208.md` for the deletion/move audit and `data/README.md` for data recovery.

Authors: Vignesh Suresh and Rithish Kumaran J. Affiliation, course and journal are omitted as requested.

Open `paper/Final_Draft.pdf` for the manuscript, `paper/Final_Draft.docx` for Word editing and `paper/Final_Draft.md` for plain-text editing. The actual experiments compare E-GraphSAGE, deep autoencoder and Isolation Forest, plus supervised edge-only and rewired-graph controls.

## Executed scope

- Official NF-UNSW-NB15-v3 CSV audited in full: 2,365,424 rows.
- Deterministic complete-window subset: 93,703 records after documented exclusions, not full-dataset model training.
- Eight estimable held-out-family folds, three model seeds, five detector variants: 120 trained checkpoints.
- Four adequately supported primary-test families; four sparse exploratory families; Analysis has no primary-test sample.
- Nominal 1% and 5% benign rank thresholds, a development F1 point, and later-window stress evaluation.
- 720 metric rows verified against saved predictions; every checkpoint replayed on the primary test.

The high primary recall is not evidence of vulnerability discovery, production readiness, universal superiority, or a new algorithm. The later-window false alarms and topology controls are central findings. Original writing and attribution do not certify a 0% similarity score or 100% novelty. See `docs/NOVELTY_AND_INTEGRITY.md`.

## Files

`src/` has dataset acquisition, audit, partitioning, models, experiments, arithmetic analysis, checkpoint verification and manuscript generation. `data/` preserves the raw archive/CSV, feature descriptions, checksums, actual counts, selected records, splits and excluded row IDs. `models/`, `results/`, `figures/`, `references/`, `docs/` and `logs/` retain the supporting work. `qa/` retains rendered manuscript pages and visual checks. `runtime/` and `tools/` are local third-party dependencies, not original research code.

## Reproduce

The saved experiment log records Python 3.14.6, PyTorch 2.14.0+cpu and scikit-learn 1.9.1. The retained local dependency runtime is for Python 3.12; use the recorded experiment versions when reproducing the original environment. Prefer a fresh environment and a copy of this folder. Install `requirements.txt`, then run the scripts in the order below. All model runs use one CPU thread. Dataset access is needed only if the raw archive is absent.

```text
python src/fetch_dataset.py
python src/audit_data.py
python src/prepare.py
python src/check_method.py
python src/run_benchmark.py
python src/verify_checkpoints.py
python src/analyze_benchmark.py
python src/audit_graph_context.py
python src/build_manuscript.py
```

The benchmark resumes complete checkpoint/score/metric triplets. To retrain from scratch, work in a fresh copied folder with an empty `models/` and generated experiment `results/` directory; retain `src/`, `configs/`, and raw data. Do not silently reuse checkpoints after changing the model or protocol. Each run creates the same row partitions on the same raw CSV. Version, runtime and serialization differences may change numerical values or hashes; wall-clock times are machine-specific. Preprocessor replay needs the included `run_benchmark.signed_log` definition.

The optional `reproduce.ps1` follows this order and stops immediately if a command fails. Scripts use the project `runtime/` directory only when its compiled NumPy extension matches the running Python version and architecture. Otherwise they use normally installed packages. This prevents Python 3.14 from loading the bundled Python 3.12 binaries.

From PowerShell in this folder, check dependencies without regenerating research outputs:

```powershell
.\reproduce.ps1 -CheckEnvironment
```

Run an individual script with `.\run_python.ps1 src/audit_data.py`, or run the full pipeline with `.\reproduce.ps1`. Both launchers accept `-PythonExecutable 'C:\path\to\python.exe'` when you want to select an interpreter explicitly. They prefer a project `.venv`, then Python on PATH, then the local Python 3.14 installation.

The ZIP includes research deliverables and the original raw archive. The already extracted 577 MB CSV, dependency runtime, renderer binaries and QA page PNGs are omitted from the ZIP to avoid duplicate bulk; all remain in this project folder. Run `fetch_dataset.py` to extract the included archive. No file was uploaded to a publisher or similarity service. The raw dataset retains its commercial-use restriction.
