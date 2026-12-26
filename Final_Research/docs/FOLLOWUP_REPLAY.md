# Reproduce the NetFlow audit

The reviewed base is Git commit `3950a9468312f12e4e7b4daf2f9b3de1f7ee7174`. The follow-up adds packet-TTL retraining, source-host holdouts, two V1 target-trained controls and a frozen external V3 neural evaluation. The new manuscript and its editable source are in `paper/Followup/`. The analysis rules are in `configs/followup_protocol.md`.

## What to give a collaborator

The local folder `Release_Packages/` contains two ZIPs. These are local review copies. GitHub includes the follow-up manuscript, analysis scripts and aggregate tables. Both ZIPs remain local.

| File | Contents |
| --- | --- |
| `followup-review.zip` | The new paper, scripts, protocol, verification report, compact tables and per-flow scores. Use this with the base checkout to verify the new tables. |
| `verification-3950a94.zip` | The 286 files omitted from the base Git tree, including the processed source, original and revision checkpoints, saved flow scores and both original V1 archives. Needed for exact historical replay. SHA-256 is `7f41d60b584eacd9088f6718216c77d32fbe3e8de858699dcd275b83d9d5206c`. |

The original 365-file manifest verifies the union of the base checkout and its companion archive. It predates the follow-up files. The SHA-256 of the frozen follow-up protocol is `958c499dffad4f7dbeec157235c2bd7004af523cd1cd58f1d68015143aee6825`. The transfer script fetches the separate BoT-IoT V3 archive from UQ when refitting the follow-up and checks its digest before scoring. That archive is 72,956,946 bytes. Official sources and dataset-specific reuse information are listed in the provenance files. [UQ dataset collection](https://staff.itee.uq.edu.au/marius/NIDS_datasets/)

## Verify the follow-up tables

For the archived review workflow, put the ZIPs beside a fresh checkout directory. Only followup-review.zip is required for Scores. These PowerShell commands assume Python 3.14 is installed with the Windows Python launcher. The recorded execution used Python 3.14.6 and the exact library versions in `requirements.txt`.

```powershell
git clone https://github.com/vki47/zero-day-network-ids.git ids-review
git -C ids-review switch --detach 3950a9468312f12e4e7b4daf2f9b3de1f7ee7174
Expand-Archive -LiteralPath .\followup-review.zip -DestinationPath .\ids-review
Set-Location .\ids-review\Final_Research
py -3.14 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\reproduce_followup.ps1 -Mode Scores
```

The verifier checks the protocol hash, 32 TTL-ablation operating points, four pooled host-holdout rows, two target-local forest rows and two external V3 checkpoint rows. It recomputes confusion counts, recall, FPR and average precision from saved predictions and checks the TTL models' thresholds against benign calibration scores. The model fitting and raw archive downloads are separate steps.

## Replay the original checkpoints

Start in `ids-review/Final_Research` after the score check. Use a fresh working copy since the historical analysis rewrites generated reports and figure files, including execution times.

```powershell
$archive = Resolve-Path ..\..\verification-3950a94.zip
if ((Get-FileHash -Algorithm SHA256 $archive).Hash -ne '7f41d60b584eacd9088f6718216c77d32fbe3e8de858699dcd275b83d9d5206c') { throw 'Unexpected base archive checksum' }
Expand-Archive -LiteralPath $archive -DestinationPath ..
.\reproduce_followup.ps1 -Mode Replay
```

Replay checks all 365 frozen input hashes before loading checkpoints. It then replays 120 checkpoints on four partitions, recomputes the 720 base metric rows, runs the 632-row revision verifier and the eight-row stump verifier. It also runs the follow-up score checks. The 1,360 historical rows include checks with different levels of evidence: some are recomputed from scores, some have checkpoint replay and some have an independent refit.

## Refit from data

In the restored checkout, run `.\reproduce_followup.ps1 -Mode Refit` to rerun the new fits and the frozen neural transfer. Each run rewrites `results/followup/`. Compare the outputs with the supplied review ZIP or a second checkout. The V3 protocol keeps the original graph and autoencoder checkpoints fixed.

A separate route for a collaborator without the 286-file archive is to use a fresh clone of main without either ZIP, install the pinned requirements, and run `.\reproduce_followup.ps1 -Mode FromRaw` in a fresh working copy. This downloads the official source and target data, rebuilds the base checkpoints and previous revision experiments, then runs the follow-up. It requires more CPU time and disk space. Training, timings and compressed files can differ at the byte level after regeneration. Use the exact companion archive for historical hash verification. The same-machine replay and follow-up refits were exercised here; the combined from-raw route was not timed or rerun end-to-end for this follow-up.

The paper PDF can be rebuilt with `.\run_python.ps1 src/build_followup_tables.py` followed by `tectonic NetFlow_Audit.tex` from `paper/Followup/`.

## Independent review

Record the commit, archive digest, OS, Python and package versions, commands run, and the first discrepancy, if any. Check the primary support counts and the two BoT-IoT confusion matrices against the flow scores. Report whether you checked arithmetic, replayed existing checkpoints, or refitted models. The same-machine reconstruction is distinct from another researcher's replication.

The draft uses the author names from the reviewed manuscript. Author affiliations, contact details, funding and conflict declarations, code licensing and the target venue require author confirmation before submission. The new draft attributes model and dataset sources and identifies AI-assisted sections in the acknowledgment.
