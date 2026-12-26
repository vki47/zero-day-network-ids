# NetFlow verification package · v1.0.0

This is a versioned research draft. The PDFs are the authors' existing combined study and teaching guide. The release adds verification evidence and documentation. A GitHub release is separate from journal peer review.

1. Read [the guide](paper/Combined/Defense_Guide.pdf), then [the paper](paper/Combined/Combined_Study.pdf).
2. In the folder containing this file run `python -B verify_release.py` with Python 3.10 or later. Expect five PASS lines followed by a scope note. The check fails on missing or changed files. Use an unmodified extraction.
3. For the interval recalculation, PDF rebuild and raw-data route, see [the reproduction guide](paper/Combined/README.md).

## What a successful check establishes

The checker verifies the attached file manifest, recomputes source recall and benign false-positive rates from counts and reconstructs external decisions in aggregate from minute totals. It checks the original source cutoffs, class denominators, 81 block evaluations, 27 pooled evaluations, 36 means and seed ranges, and 27 pooled AUROCs. AUROC uses sums of doubled midranks computed across each pooled target, with half credit for ties. The standard check cannot confirm individual scores, rank assignments, model training or the validity of the sampling design. The optional extended check reruns the bootstrap and compares regenerated outputs in a temporary directory.

## Packaging audit

The paper describes the full archive held by the authors. This package contains code and aggregate tables. It excludes IP addresses from flow-level records, raw archives, per-flow predictions and learned weights. The earlier repository cited in the paper requires access. An authorized recipient can perform the compact checks offline without GitHub access. No new license is granted for the underlying datasets.

The [class-specific exclusion audit](results/combined/selection_by_class.csv) was added after manuscript preparation. For the one-minute boundary rule, rates below use all selected rows within a class before deduplication. A label of 1 means attack. Remaining exact duplicate and source-overlap exclusions are recorded in each capture's support table.

| V3 capture | Attacks crossing the boundary | Benign flows crossing the boundary |
| --- | ---: | ---: |
| BoT-IoT | 498,849 / 1,067,828 (46.72%) | 524 / 1,995 (26.27%) |
| ToN-IoT | 2,259 / 588,306 (0.38%) | 1,421 / 745,385 (0.19%) |
| CIC-2018 | 7,486 / 182,610 (4.10%) | 146,315 / 1,078,065 (13.57%) |

The evaluation covers the retained flows. Exclusion rates differ between classes and captures. These counts alone cannot determine performance on excluded flows.

## Independent check record

Please record operating system, Python version, release tag and ZIP digest, commands and any discrepancies. State whether you checked hashes, recalculated tables, rebuilt scores or refitted models. The authors' checks were on the same machine. No independent replication is claimed.
