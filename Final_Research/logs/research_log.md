# Research execution record

Work began on 30 September 2026 and the final manuscript was completed on 1 October 2026, Asia/Calcutta.

The prior dossier locked E-GraphSAGE, deep autoencoder and Isolation Forest with NF-UNSW-NB15-v3. The older package executed synthetic baselines only and is preserved. This run acquired the official archive, verified the user-supplied CSV has the same SHA-256, audited all 2,365,424 rows, and recorded label, missingness, infinity and timestamp checks.

The fixed window selection retained 119,609 rows after exact-record duplicate removal. Boundary and cross-partition modeled-attribute purges retained 93,703. The benchmark configuration was written before model runs, with seed 20260930 for groups and 7/19/43 for models. It is not externally preregistered. Execution repairs addressed access permissions, infinite numeric inputs and a Python module-name collision; no model setting was tuned using test performance. Later edits affected figures, document layout, descriptive endpoint audits and dependency-version recording.

All eight estimable folds, three seeds and five variants completed: 120 checkpoints and 720 metric rows. Analysis lacks a primary-test denominator and is explicitly not estimable. Four families meet the primary support rule of 20 test examples. The same observations recur across folds and seeds.

Every checkpoint was replayed on the primary test; all predictions matched saved scores within tolerance. Independent score arithmetic verified all confusion matrices, AP values and benign rank thresholds. Method checks tested edge-message aggregation, label independence, consistent node relabeling and rewiring degree preservation. The descriptive endpoint audit was added after evaluation and did not affect model selection or inference.

The principal result is high recall with different calibration behavior: original E-GraphSAGE reaches 100% mean unseen recall on the supported primary families, but later FPR rises to 11.04% at nominal 1% thresholds. Rewiring matches unseen recall, so the study does not establish a benefit from original endpoint relations. Primary-test endpoint groups are binary-label homogeneous and each window has few IP nodes, further limiting generalization.

Original prose, saved references, scientific figures, code, data manifests, models, scores, metrics and documents were written under Final_Research. PDF and Word outputs were rendered for visual review. Word's default title rule, caption colors, figure tick labels and table pagination were corrected. The official LibreOffice renderer was extracted under this folder for validation; its downloaded MSI SHA-256 matches the official mirror metadata.

Author names were supplied by the user: Vignesh Suresh, then Rithish Kumaran J. Affiliation, course and journal were left unspecified. No plagiarism-service upload, guaranteed novelty claim, external submission, invented metric, dataset relabeling or public publication was performed.
