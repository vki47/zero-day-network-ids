# NetFlow benchmark shortcuts and threshold transfer

A single split on minimum packet time-to-live (TTL) caught every held-out attack in four supported families with zero false alarms among 10,543 benign flows. Each family appeared in only three test minutes. After retraining without either packet TTL field, the graph model and random forest still achieved perfect recall on those families.

The frozen thresholds failed on a separate BoT-IoT capture. The graph detector missed all 96,406 retained attacks. The autoencoder flagged every flow, including all 595 benign flows. The within-capture results alone cannot establish zero-day detection in a new network.

## Read the papers

| Draft | What it covers |
| --- | --- |
| **[Current NetFlow audit](Final_Research/paper/Followup/NetFlow_Audit.pdf)** · 3 pages | TTL removal, host holdouts, target-trained controls and frozen transfer |
| [Earlier full study](Final_Research/paper/Revision_20261208/Revised_IEEE_Paper.pdf) · 12 pages | Methods, model comparisons and sensitivity analyses |

[Paper sources and version guide](Final_Research/paper/README.md) · [Research presentation](Presentations/Research_20261027/SRM_Research_Presentation.pptx)

## Check the evidence

- Read the [frozen protocol](Final_Research/configs/followup_protocol.md) and [aggregate results](Final_Research/results/followup/).
- Inspect the [score checks](Final_Research/results/followup/score_verification.json) and [same-machine replay record](Final_Research/qa/followup_replay.json). Independent replication remains pending.
- Follow the [reproduction guide](Final_Research/docs/FOLLOWUP_REPLAY.md) for archive requirements and the raw-data workflow.

The repository includes the follow-up code, manuscript and tables. The two local review archives contain per-flow scores and historical artifacts needed for exact replay. They are excluded from Git. The availability statement in the frozen manuscript predates this repository update.

## Earlier work

The [revision notes](Final_Research/docs/REVISION_20261208.md) and [cleanup record](Final_Research/docs/CLEANUP_20261208.md) describe the earlier snapshot. Historical paths remain intact for scripts and manifests.
