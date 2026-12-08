# Manuscript review record — 3 October 2026

Reviewed the complete latest draft and revised its scientific framing, literature coverage, definitions, methods explanation, uncertainty reporting and presentation. The final PDF is a 12-page export of the final Word manuscript. All 12 pages were visually inspected after the last changes; tables, figures, captions, equations, bibliography and page breaks are clean. Reference URLs are clickable in both formats. The author and venue details requested by the editor remain unfilled at the user's request.

## Changes

Expanded the bibliography from 12 to 20 relevant references, all cited at supporting passages and ordered by first citation. Added prior work on autoencoders and operational evaluation, underlying dataset lineage, precision-recall metrics, optimization and concept drift. Corrected the temporal dataset paper to its published title and seven-author list; the arXiv record retains a different title and author list. Added structured BibTeX fields with stable source keys and prevented the archive builder from overwriting that library with unstructured notes.

Clarified the experimental sequence, metric denominators, family/seed averaging and the distinction between macro summaries and pooled metrics. Added Table 8 from saved bootstrap diagnostics. Removed draft labels and submission logistics from the manuscript, improved heading hierarchy, added hanging reference indentation and hyperlinks, and retained a specific AI-assistance disclosure. Corrected the README's environment description to match the saved experiment log.

## Numerical verification

Independently recomputed every saved confusion matrix, AP value and nominal rank threshold from per-flow score files: 720 of 720 rows passed. The first seven tables match the pre-review draft exactly. Table 8 reads existing uncertainty estimates and is identified as descriptive, conditional window resampling. The retained checkpoint verification records 120 successful replays; models were not retrained for this editorial revision.

## Scientific scope assessed

The paper makes an empirical contribution on one retained NF-UNSW-NB15-v3 sample. Family withholding does not establish novel-vulnerability discovery. Group and exact-attribute purges do not remove campaign dependence or near-duplicate behavior. Three model seeds do not provide independent data replications. An endpoint-only graph head, label-pure endpoint groups and equivalent recall after rewiring constrain claims about relational learning. Later-window false alarms constrain deployment claims. These issues are explicitly discussed; additional independent traffic would require additional research, not editorial changes.

## Attribution map

| Manuscript reference | Primary source checked | Use in manuscript |
| --- | --- | --- |
| 1 | [Isolation Forest](https://cs.nju.edu.cn/zhouzh/zhouzh.files/publication/icdm08b.pdf) | Isolation-based detector |
| 2 | [Hindy et al.](https://strathprints.strath.ac.uk/74246/) | Existing deep autoencoder attack detection |
| 3 | [E-GraphSAGE](https://arxiv.org/abs/2103.16329) | Edge-aware graph IDS |
| 4 | [Sommer and Paxson](https://doi.org/10.1109/SP.2010.25) | Operational IDS evaluation concerns; paper text also checked in the university-hosted copy |
| 5 | [Arp et al.](https://www.usenix.org/conference/usenixsecurity22/presentation/arp) | Security-ML evaluation pitfalls |
| 6 | [Kitsune](https://arxiv.org/abs/1802.09089) | Autoencoder ensemble precedent |
| 7 | [GraphSAGE](https://arxiv.org/abs/1706.02216) | Inductive neighborhood aggregation |
| 8 | [Reference implementation](https://github.com/waimorris/E-GraphSAGE) | Adapted graph message/update implementation |
| 9 | [Anomal-E](https://arxiv.org/abs/2207.06819) | Self-supervised graph-based detection |
| 10 | [SAFE](https://arxiv.org/abs/2502.07119) | Masked representation learning and novelty detection |
| 11 | [GraphIDS](https://papers.nips.cc/paper_files/paper/2025/hash/9ddb13ae9150f99298065d889f951014-Abstract-Conference.html) | Joint representation and reconstruction learning |
| 12 | [Time Matters](https://ieeexplore.ieee.org/document/11498288/) | Temporal NetFlow extension; metadata also checked against UQ author records and Crossref |
| 13 | [UQ dataset portal](https://staff.itee.uq.edu.au/marius/NIDS_datasets/) | Actual v3 distribution and feature descriptions |
| 14 | [Angelopoulos and Bates](https://arxiv.org/abs/2107.07511) | Rank calibration and its assumptions |
| 15 | [UNSW-NB15](https://research.unsw.edu.au/projects/unsw-nb15-dataset) | Original benchmark provenance |
| 16 | [NetFlow datasets](https://arxiv.org/abs/2011.09144) | NetFlow conversion and common feature representation |
| 17 | [Gama et al.](https://repositorio.inesctec.pt/handle/123456789/5370) | Concept drift and adaptation context |
| 18 | [IsolationForest API](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html) | Implementation and scoring orientation |
| 19 | [Adam](https://arxiv.org/abs/1412.6980) | Optimization algorithm |
| 20 | [Saito and Rehmsmeier](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432) | Precision-recall evaluation of imbalanced classifiers |

The paper uses source-attributed synthesis rather than copied source passages. No external similarity checker was available or run; this review does not certify an absence of plagiarism or a numerical originality percentage. The literature search was targeted and is not presented as a systematic review. See `SUBMISSION_NOTES.md` for remaining submission details and venue-dependent requirements.

## Final prose and title review

The final title is **Unseen Attack Detection in NetFlow Traffic: Calibration Transfer and Graph Topology**. A further editorial pass revised the abstract and 18 paragraphs for natural phrasing, clearer explanations and less repetition. All eight tables, 20 references and equations are unchanged. All 12 pages of the final DOCX export were visually inspected; page geometry checks found no text outside the page boundaries. The PDF is the exact export of that reviewed DOCX. Author and submission details remain unfilled at the user's request.
