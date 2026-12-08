# Publication review report

Prepared 9 October 2026. Package completed 10 October 2026.

Author: Vignesh Suresh.

## Manuscript preparation

The latest Final_Draft manuscript was used as the source. Its scientific argument, results and limitations were retained. The author line and document metadata now identify only Vignesh Suresh. References to the manuscript's authors were corrected to the singular. Abbreviations for Isolation Forest, autoencoder, average precision and false-positive rate were clarified, along with the detector abbreviations and standard deviations in Table 4.

The review manuscript uses 12-point Times New Roman body text, 1.5 line spacing, a single column, numbered sections, page numbers and continuous line numbering at five-line intervals. Tables and reference entries use more compact spacing. Table headers repeat if a table is split, rows cannot split across pages, and figures stay with their captions. Four equations remain editable Word mathematics. All 18 pages of the final export were visually inspected.

## Verification completed

- All eight tables retain the source manuscript's cell content exactly.
- All four figure objects and all four native equations were preserved.
- Every one of the 20 bibliography entries is cited in the manuscript; the BibTeX file contains 20 entries.
- All 720 metric rows were independently recomputed from saved per-flow predictions. Checks covered confusion counts, sample support, precision, recall, F1, false-positive rate, unseen and known recall, average precision and calibration rank thresholds.
- The final PDF matches the rendered Word export byte for byte.
- The PDF contains the sole author name, all reference numbers and all 18 page numbers. No replacement characters or words outside the checked page boundaries were found.
- The original manuscript and experimental outputs were preserved. No models were retrained during this preparation.

The existing research package records replay verification of 120 saved checkpoints. That replay was not repeated during this formatting task; the numerical checks above were performed again on saved predictions.

## Scientific review scope

The paper's claims are restricted to the retained NF-UNSW-NB15-v3 sample. Its methods distinguish supervised graph and MLP training from benign-only anomaly detection, primary grouped random windows from later windows, and a nominal calibration target from an operational guarantee. Sparse attack-family support, shared test observations, conditional bootstrap intervals, degree-preserving rewiring, endpoint label purity and offline graph context remain explicit limitations. Near-perfect observed recall is not presented as proof of discovering new vulnerabilities or of production readiness.

The bibliography and attribution were checked against the existing review records. Primary-source records were additionally checked for [E-GraphSAGE](https://arxiv.org/abs/2103.16329), [rank-calibration background](https://arxiv.org/abs/2107.07511) and the [UQ dataset distribution](https://staff.itee.uq.edu.au/marius/NIDS_datasets/). This was not a new systematic literature search or an external similarity-service assessment.

## Submission status

The package is ready for author and publication review in a journal-neutral format. No journal has been selected. Affiliation, corresponding email, applicable author declarations and a reviewer-accessible reproducibility archive address still require author input. The Submission_Checklist lists these items. No submission or public upload has been made.

The full research package remains in C:/Projects/zero-day-network-ids/Final_Research. This folder includes selected supplementary result files and experimental documentation, rather than all checkpoints and per-flow predictions.
