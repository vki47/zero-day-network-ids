# Submission status — 3 October 2026

The revised manuscript has 20 cited references, eight result tables, four figures, editable Word equations, a structured BibTeX library and source-attributed related work. Its contribution is an empirical study of unseen-family detection, calibration transfer and topology controls. It is prepared in a journal-neutral format; no target journal has been selected.

Author affiliations, corresponding-author email, funding, conflicts of interest and actual author contributions remain unfilled at the authors' request. They have not been inferred or replaced with negative declarations. Before submission, the authors must provide these details, approve the scientific interpretation and select a journal whose scope and article requirements match the study. Venue-specific formatting, declarations, cover-letter attestations and a public data/code archive address cannot be finalized until those choices are made. The local reproducibility package is available; no public repository has been created or claimed.

## Integrity and review

- Every bibliography entry is cited in a relevant passage; numeric citations follow first appearance. The BibTeX keys remain stable across citation reordering.
- The eight added sources cover the underlying UNSW-NB15 data, earlier NetFlow conversion, operational IDS evaluation, security-ML evaluation pitfalls, Kitsune, precision-recall evaluation, Adam and concept-drift adaptation.
- The temporal dataset citation uses the published IEEE Access title, seven-author list, volume, pages and DOI, checked against the publisher and UQ author records. Its earlier arXiv title and author list differ; they were not combined into the journal citation.
- The original seven numerical tables are unchanged. All 720 saved metric rows were independently checked against per-flow predictions, including confusion counts, average precision and rank thresholds. Table 8 is drawn from existing window-bootstrap results, not a new experiment.
- Whole-draft editorial review covered terminology, claim scope, scientific attribution, calibration assumptions, supervision differences, data lineage, metric definitions, uncertainty, limitations and availability statements.
- No iThenticate, Turnitin or other similarity-service scan was performed. A reference count does not establish absence of plagiarism. A later similarity report needs human review of matched passages, quotations, attribution and unavoidable technical language; a raw percentage is not a verdict.
- The present evidence remains a single-dataset, single-split benchmark study with correlated flows, sparse families and offline full-window inference. Additional independently captured data would strengthen external validity. The paper does not claim exploit discovery, a new algorithm or production readiness.

## Submission assets

Use `paper/Final_Draft.docx` as the editable manuscript and `paper/Final_Draft.pdf` as the review copy. `references/references.bib` contains structured bibliography records. `figures/` retains manuscript images and vector PDF figures. `results/` supplies detailed metrics, bootstrap intervals and score files. `configs/`, `src/`, `models/` and data manifests support reproduction. The updated root `Final_Research_Package.zip` includes the research package and checksum manifest.

The underlying public dataset retains its displayed commercial-use restriction. Preserve dataset provenance and license materials with any future deposit. No submission, external upload or publisher contact has been made.

Acceptance and revision requirements are decided by editors and reviewers. These files reduce avoidable submission and review problems; they do not guarantee acceptance or eligibility for every journal.
