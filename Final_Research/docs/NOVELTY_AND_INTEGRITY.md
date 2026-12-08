# Contribution and research integrity

This project implements and compares three established algorithms. E-GraphSAGE is attributed to Lo et al.; the graph layers follow the edge-message design in their public reference implementation. GraphSAGE, Isolation Forest, reconstruction anomaly detection, rank thresholding and window bootstrapping are prior methods. The implementation in `src/` is written for this project, with method attribution; the authors' notebook is saved only as source material and is not executed.

The contribution is an auditable real-data experiment on NF-UNSW-NB15-v3 with explicit family exclusion, matched final tests, benign rank calibration, separate supervision controls and later-window transfer. Its evidence includes negative outcomes and topology controls. This is an empirical contribution, not a claim that a new algorithm has been invented or that no similar comparison has ever appeared.

The targeted literature review covers foundational methods, Anomal-E, SAFE and GraphIDS, alongside the dataset's temporal analysis. This is not an exhaustive systematic review or a proof of worldwide priority. Published performance numbers are not imported into experimental tables.

The manuscript is newly written and sources are cited. No commercial similarity checker was run, so a 0% similarity or plagiarism score is not certified. Similarity and plagiarism are not equivalent; legitimate references and standard terminology can match other documents. No percentage of scientific novelty can be certified.

Every reported result must be traceable to saved predictions from the actual CSV. Synthetic pilot results remain in the original folder and are excluded from the new manuscript's result tables. Unseen means an excluded attack label, not discovery of an unknown exploit. The user supplied the author names; affiliation, course and journal are deliberately omitted.

The manuscript and implementation were prepared with AI assistance. The named authors must review the argument, confirm authorship responsibilities, and follow their institution's or eventual venue's disclosure rules. No external submission or similarity-service upload has been performed.
