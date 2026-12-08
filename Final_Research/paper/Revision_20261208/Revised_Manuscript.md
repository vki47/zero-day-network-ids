# An Audit of Unseen-Family Detection and Threshold Transfer in NetFlow Traffic

Supervision controls, graph context diagnostics and cross-dataset tabular transfer

Vignesh Suresh and Rithish Kumaran J

## Abstract

An intrusion detector may recognize an attack family absent from training and still generate too many false alarms when traffic changes. We examine this problem by comparing E-GraphSAGE, a deep autoencoder and Isolation Forest on NF-UNSW-NB15-v3. An edge-only classifier and a separately trained rewired graph help assess the role of supervision and endpoint relationships. Label-independent window selection and documented exclusions leave 93,703 flows. We evaluate eight held-out attack families using three model seeds and summarize the four families with at least 20 primary-test examples. At a nominal 1% benign calibration target, mean unseen-family recall is 100.00% for E-GraphSAGE, 100.00% for the autoencoder and 2.14% for Isolation Forest. Their observed primary-test false-positive rates are 0.14%, 2.77% and 1.01%, respectively. In later windows, E-GraphSAGE retains 100% mean unseen recall, but its false-positive rate rises to 11.04%. The rewired graph also achieves 100% unseen recall, showing that this result does not depend on the original endpoint relationships. A post-review one-feature decision stump, selected on development data, reproduces 100% primary recall with zero observed false alarms using only MIN_TTL. Additional exploratory tests include stronger baselines, three fresh window selections, context interventions, oracle rolling calibration and common-feature tabular transfer to two external captures. Source thresholds fail badly on the external captures; oracle recalibration loses most attack recall. The conclusions apply to the retained benchmark sample; they do not demonstrate discovery of previously unknown vulnerabilities. Saved predictions and replayed checkpoints support reproduction of the results.

Keywords: unseen attack families; E-GraphSAGE; autoencoder; Isolation Forest; NetFlow; calibration transfer; topology ablation.

## 1 Introduction

Network traffic can contain attacks that were absent from a detector's training data. Withholding an attack family offers a practical way to study this problem. Here, an unseen attack is a flow from a dataset family excluded from model fitting, checkpoint selection and threshold calibration. This definition concerns generalization across attack labels: it does not imply that the underlying vulnerability is newly discovered. Other attack families may still share endpoints or traffic patterns with the withheld family.

We compare three approaches to learning from traffic. Isolation Forest identifies unusual feature vectors [1]. A reconstruction autoencoder learns patterns in benign traffic, an approach previously studied for zero-day-labelled attack detection [2]. E-GraphSAGE combines flow attributes with neighborhood information to classify graph edges [3]. The graph model also learns from known attack labels, so its comparison with the two benign-trained detectors reflects differences in both architecture and supervision. An edge-only supervised classifier and a rewired graph help us interpret those differences.

Our evaluation addresses three questions: how well each detector recognizes withheld attack families at the same nominal calibration target; whether the chosen threshold remains useful in later traffic; and how much the graph result depends on the original endpoint relationships. We compare all detectors on the same test flows. The study contributes an audited, reproducible comparison and evidence that high graph recall can persist after those relationships are disrupted.

## 2 Related work and research position

Performance on a benchmark is only one part of evaluating an intrusion detector. Sommer and Paxson highlight the variability of benign traffic, the cost of errors and the difficulty of realistic evaluation [4]. Arp et al. show how biased samples and leakage can distort results in security machine learning [5]. We address these concerns through explicit exclusion checks, a separate calibration partition and evaluation on later windows. The resulting experiment remains a controlled benchmark study.

Autoencoders have a well-established role in intrusion detection. Kitsune uses an ensemble of autoencoders to detect anomalies online [6], and Hindy et al. study deep learning for zero-day-labelled attacks [2]. Our baseline uses a single dense autoencoder and scores tabular flow features offline. It therefore differs from Kitsune in representation and operating setting. The comparison asks how this straightforward reconstruction model behaves under family exclusion and threshold transfer.

GraphSAGE introduced inductive neighborhood aggregation for graph representations [7]. E-GraphSAGE applies edge-aware graph learning to flow classification [3]. We follow the message and node-update pattern in its public implementation [8], with a smaller hidden width, separate graphs for each time window and aggregation over all neighbors. These changes adapt the established architecture to our experiment; the implementation does not reproduce the original hyperparameters exactly.

Several studies use learned representations for network anomaly detection. Anomal-E learns self-supervised edge representations from flow attributes and graph structure [9]. SAFE combines masked reconstruction with novelty detection [10], while GraphIDS learns local graph representations together with reconstruction [11]. Our work builds on this broader literature by examining calibration transfer and topology controls. Their published scores are not directly comparable with our results because their datasets, features, supervision and partitions differ.

NetFlow v3 extends standardized flow features with temporal information [12]. We use the CSV and feature descriptions distributed by the University of Queensland [13]. Rank-based calibration provides an established statistical basis for choosing a threshold [14], although its assumptions require care with correlated traffic and graph-based scores. Together, these strands of prior work motivate an evaluation that considers recall, false alarms and threshold transfer. The literature review is targeted rather than systematic.

The data lineage begins with UNSW-NB15 [15], followed by the NetFlow conversion of multiple intrusion datasets [16] and the temporal v3 extension [12]. These versions have different feature sets and record counts and cannot be treated as interchangeable benchmarks. Concept-drift research distinguishes changes in the data distribution from changes in the input-label relationship [17]. We measure threshold-transfer failure, but do not establish a particular type of concept drift; the rolling diagnostic added in the revision uses oracle benign labels.

## 3 Dataset acquisition and audit

The official archive was acquired on 30 September 2026. The CSV has 2,365,424 records, 53 input fields and two label fields. We counted 2,237,731 benign and 127,693 attack flows. Binary and multiclass labels agree on every row. The CSV SHA-256 is 4ebb97bd74412d566137d95a6fc3ffd8f374f1cf8cfe204d007848e7a668f9b5. The dataset supplied by the authors matches that hash. The unchanged CSV, archive metadata and downloaded feature descriptions are retained in the research package.

The website lists 127,639 attack rows, but the distributed CSV contains 127,693. The Analysis, Backdoor and Shellcode counts also differ. Table 1 follows the CSV labels used in the experiment. We retain these labels and document the discrepancies so that the counts can be reproduced. The download record describes permitted reuse with a commercial-use restriction, which remains attached to the source data.

Table 1 Audited full CSV counts and retained primary-test support

| Class | Raw CSV | Primary test |

| --- | --- | --- |

| Benign | 2,237,731 | 10,543 |

| Exploits | 42,748 | 97 |

| Fuzzers | 33,816 | 174 |

| Generic | 19,651 | 33 |

| Reconnaissance | 17,074 | 42 |

| DoS | 5,980 | 11 |

| Backdoor | 4,659 | 1 |

| Shellcode | 2,381 | 3 |

| Analysis | 1,226 | 0 |

| Worms | 158 | 1 |

A deterministic SplitMix64 rule selects approximately 5% of complete 60-second start-time windows, without reading attack labels. The selection contains 119,609 records in 77 windows after 610 exact record duplicates are removed. We then exclude 1,302 flows whose end timestamps reach beyond their window and purge 24,604 records with modeled raw attributes repeated in a different partition. This leaves 93,703 records. Purging prioritizes training, then development, calibration, primary test and later windows. Exact modeled-attribute matching may remove legitimate repeated traffic; it intentionally provides a stricter comparison and changes the class mixture.

The full audit finds 63,425 missing and 59,068 infinite values in SRC_TO_DST_SECOND_BYTES, and 122,493 infinite values in DST_TO_SRC_SECOND_BYTES. Absolute timestamps are milliseconds since epoch. We retain the IAT summaries as numeric fields without asserting units beyond the supplied descriptions, which contain text inconsistencies. The raw data remain unchanged; infinities are replaced by missing values only in the model view.

## 4 Experimental design

We reserve the last 20% of the selected windows by start time for a later-window stress evaluation. Earlier windows are shuffled with seed 20260930 and allocated by fixed group fractions 55/15/15/15, using integer rounding and assigning the remainder to the primary test. The primary design is a grouped random split over earlier traffic; it is not a chronological training-to-primary-test experiment. No window, row ID or modeled raw-attribute hash intersects partitions after purging. This does not prove that distinct windows come from independent attack campaigns.

Table 2 Retained partitions before family exclusion

| Partition | Windows | Rows | Benign | Attacks |

| --- | --- | --- | --- | --- |

| train | 33 | 44,820 | 43,109 | 1,711 |

| development | 9 | 9,716 | 9,241 | 475 |

| calibration | 9 | 10,142 | 9,621 | 521 |

| test | 10 | 10,905 | 10,543 | 362 |

| later | 16 | 18,120 | 16,419 | 1,701 |

For each family present in the primary test, all its training, development and calibration records are excluded, including the corresponding graph edges. Test and later-window records retain the observed label mixture. We execute eight exclusion folds. Exploits, Fuzzers, Generic and Reconnaissance have at least 20 primary-test examples and form the principal macro average. DoS has 11, Shellcode three, and Backdoor and Worms one each; these results are exploratory. Analysis has no primary-test example and is not estimable. The threshold of 20 is a support rule, not evidence that these samples or windows are statistically independent.

E-GraphSAGE, the edge-only MLP and the rewired graph are trained on benign and known-attack labels. The autoencoder and Isolation Forest use only benign training records. All methods use the same benign-fitted attribute transformer and final test observations. Calibration graphs contain benign and known-attack context with the held-out family removed; only benign calibration scores determine the rank threshold. At test time, completed windows contain their full unlabeled mixture. This distinction can itself affect graph score distributions and is part of the observed calibration-transfer problem.

## 5 Preprocessing and detector implementations

Tabular inputs exclude labels, family names, row IDs, partition indicators, absolute timestamps, source and destination IPs, ephemeral source port and DNS transaction ID. Source and destination IPs define graph nodes only. PROTOCOL, L7_PROTO and destination port are one-hot encoded with training-defined infrequent categories at minimum frequency 20. Unknown categories enter an infrequent bucket where one exists, otherwise an all-zero categorical block. Numeric infinities become missing values, training-benign medians impute them, and a signed log1p transform precedes training-benign standardization. The shared model view has 117 attributes. No held-out family or final-test statistics fit this transformer.

## 5.1 Isolation Forest and deep autoencoder

Isolation Forest uses 200 trees, max_samples 256, one worker and score orientation equal to negative score_samples [1,18]. Its threshold is external to the fitted forest. The autoencoder uses dimensions 117-64-32-8-32-64-117, ReLU hidden layers and linear reconstruction. Adam [19] has learning rate 0.001 and weight decay 0.0001; batch size is 512. It trains for 30 epochs and selects the checkpoint with the smallest separate benign-development reconstruction MSE. The reconstruction score is the mean squared error over transformed attributes.

```text
s_AE(x) = (1 / d) sum_j (x_j - reconstruction_j(x))^2
```

The autoencoder reconstructs categorical blocks as real-valued outputs using the same squared-error loss as the standardized numeric fields. It does not use a separate categorical likelihood or per-feature calibration. For a given seed, AE and IF receive the same benign training data across family folds. Those folds therefore evaluate the same benign-learning setup against different withheld families; they do not provide independent training-data replications.

## 5.2 Edge-aware graph aggregation

Each retained window defines an independent IP-endpoint multigraph. Parallel flows remain separate edge records. Reverse messages carry the same flow attributes, producing bidirectional aggregation. Constant node vectors have dimension 117. Following the reference implementation, a linear map acts on concatenated neighbor states and flow attributes; incoming messages are averaged and combined with the previous self state [8]. Two layers have hidden width 32. A linear binary head uses concatenated source and destination embeddings. The target edge attributes are not directly concatenated into that head.

```text
m_(u,v)^k = W_msg^k [h_u^(k-1) || x_(u,v)] + b_msg^k
```

```text
h_v^k = ReLU(W_update^k [h_v^(k-1) || mean_u m_(u,v)^k] + b_update^k)
```

```text
s_E(u,v) = w^T [h_u^2 || h_v^2] + b
```

The implementation uses all within-window neighbors rather than a stochastic fixed fan-out, and omits dropout. Training uses one complete window per optimizer step, a shuffled window order each epoch, and binary cross-entropy with positive weight equal to the training benign/known-attack ratio. Model selection maximizes known-attack development AP. Both graph and tabular supervised controls run 30 epochs with the same optimizer settings. Inference is offline: other unlabeled flows in the completed window can influence an edge score. It is not a causal online detector.

## 5.3 Controls for supervision and topology

The edge-only MLP has dimensions 117-64-32-1 and the same known-attack training objective and development selection criterion. It checks whether supervised attribute learning alone can recover similar performance, although architecture and parameter count differ from the graph network. The rewired control separately trains the graph architecture after permuting destination indices within each window with a fixed random generator. Source and destination degree sequences and all flow attributes remain intact, while endpoint associations change. This can create new self-loops or parallel associations. It tests dependence on the original relations, rather than removing every structural statistic or providing a causal intervention.

## 6 Calibration metrics and verification

The evaluation proceeds in a fixed order: select and purge windows; exclude one family from training, development and calibration; fit the shared transformer using training-benign records; fit each detector and select its checkpoint on development records; derive thresholds from calibration or development only; and freeze the complete pipeline before scoring primary and later windows. The same procedure is repeated for every family and model seed. No final-test outcome selects an epoch, feature transformation or threshold.

For n benign calibration scores sorted in ascending order, we select rank k = ceil((n+1)(1-alpha)), threshold t = s_(k), and predict attack when score > t. Targets alpha are 0.01 and 0.05. A third operating point derives from the largest development precision-recall F1 value and its associated score threshold; because deployed predictions use strict greater-than, threshold ties can make its realized F1 differ slightly from the curve convention. No test score chooses a threshold.

The usual marginal rank argument requires exchangeable benign observations evaluated by an appropriately fixed scoring rule [14]. Correlated windows and the graph model's joint neighborhood scoring do not establish that condition. We therefore call alpha a nominal calibration target and measure actual test FPR. We do not claim a distribution-free 1% operational guarantee for the graph detector or under temporal change. A threshold that has good ranking on both periods can still transfer poorly when absolute score levels change.

Average precision (AP) is the noninterpolated sklearn average of precision at recall increments, not trapezoidal PR area. Unless explicitly designated family-versus-benign, AP uses every attack in the retained test. Unseen recall counts detected records of the excluded family; known recall excludes that family. Precision, F1 and FPR are computed from saved confusion counts. Family-specific AP is also saved. All seed means use seeds 7, 19 and 43 on fixed observations. Folds share final-test rows, so neither fold repetition nor model-seed variation establishes independent data replication.

For attack-positive confusion counts, precision = TP/(TP+FP), recall = TP/(TP+FN), FPR = FP/(FP+TN), and F1 = 2TP/(2TP+FP+FN). Unseen recall uses only held-out-family positives in its numerator and denominator. Precision-recall analysis is useful for this imbalanced test mixture [20], but precision and AP depend on prevalence. The main tables average seed-level metrics within each supported family and then give each of the four families equal weight; they are not metrics from a single pooled confusion matrix. AP is computed separately for each fold and seed before averaging.

We replayed all 120 trained checkpoints on development, calibration, primary-test and later-window partitions and verified every saved score within numerical tolerance. Independent arithmetic recomputed all 720 confusion matrices, AP values and nominal benign rank thresholds. Graph checks confirm label-independent construction, invariance to consistent node relabeling, score dependence on attributes, degree preservation under rewiring, and agreement with hand-computed incoming means. The package retains configurations, histories, checkpoints, exclusions and per-flow scores.

Descriptive percentile intervals resample the ten primary-test or sixteen later windows 1,000 times after averaging confusion counts over model seeds. Replicates without any unseen flow are omitted for recall intervals and their counts are recorded. These intervals condition on fitted models and the selected windows. With a family present in few windows, all-success recall can give a degenerate 100%-100% bootstrap interval; that is not certainty about future attacks. We report no campaign-independent coverage or significance test.

## 7 Results

## 7.1 Primary test at the nominal one percent target

Table 3 Mean primary-test performance over four supported family folds and three seeds

| Detector | Unseen % | Known % | FPR % | Precision % | AP |

| --- | --- | --- | --- | --- | --- |

| Isolation Forest | 2.14 | 1.41 | 1.01 | 4.16 | 0.0907 |

| Deep autoencoder | 100.00 | 100.00 | 2.77 | 55.36 | 0.9906 |

| E-GraphSAGE | 100.00 | 100.00 | 0.14 | 96.26 | 0.9997 |

| Edge-only MLP | 99.31 | 99.61 | 0.87 | 79.69 | 0.9963 |

| Rewired E-GraphSAGE | 100.00 | 100.00 | 0.02 | 99.45 | 1.0000 |

Both E-GraphSAGE and the autoencoder detect every unseen primary-test flow in the four supported families across all three seeds. Their false-alarm rates differ: E-GraphSAGE averages 0.14% FPR and the autoencoder 2.77%. Isolation Forest detects 2.14% of unseen flows at 1.01% FPR. With only 362 attacks among 10,905 test flows, small changes in benign false alarms have a substantial effect on precision. The autoencoder and supervised detectors also rank attacks well, whereas Isolation Forest has mean AP 0.0907. These comparisons apply to this selected split.

Table 4 Primary-test unseen recall mean and seed SD in percent

| Family | n | IF | AE | E-SAGE | MLP | Rewired |

| --- | --- | --- | --- | --- | --- | --- |

| Exploits | 97 | 0.34 (0.60) | 100.00 (0.00) | 100.00 (0.00) | 97.25 (1.57) | 100.00 (0.00) |

| Fuzzers | 174 | 0.57 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

| Generic | 33 | 6.06 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

| Reconnaissance | 42 | 1.59 (1.37) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

| DoS | 11 | 6.06 (5.25) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

| Backdoor | 1 | 0.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

| Shellcode | 3 | 0.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

| Worms | 1 | 0.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

Table 4 includes the sparse families so that the reported recall can be read alongside its denominator. Detecting the only Backdoor or Worms example gives 100% observed recall, but says little about performance on future examples. Analysis has no primary-test flow, so its recall cannot be estimated. The result files provide every fold, seed and operating point, including both supervised controls.

![Figure 1 Unseen-family recall at nominal 1% calibration FPR. Denominators and sparse-family flags are shown. Controls share each fold's final observations.](../../figures/family_recall.png)

Figure 1 Unseen-family recall at nominal 1% calibration FPR. Denominators and sparse-family flags are shown. Controls share each fold's final observations.

## 7.2 Topology controls

The rewired graph obtains 100% unseen recall in all four supported folds, matching E-GraphSAGE. It also has mean primary-test AP 1.0000 and FPR 0.019%, compared with 0.9997 and 0.144% for the original graph. Thus the original endpoint associations are unnecessary for attaining high recall in this setup. This does not imply that graph structure is irrelevant in other networks: the rewired model preserves degree information, flow statistics and a shared laboratory environment.

The edge-only MLP achieves 99.31% macro unseen recall and 0.873% FPR. Its recall shortfall occurs in the Exploits fold, where E-GraphSAGE exceeds it by 2.75 percentage points in the seed mean. The paired window bootstrap gives a descriptive interval of 1.59 to 4.27 points for that difference; the corresponding difference against rewiring is zero. An advantage over this MLP cannot be uniquely attributed to correct relational structure when rewiring matches the graph recall. Different capacity, optimization and information aggregation remain alternative explanations.

## 7.3 Transfer to later windows

Table 5 Mean later-window performance at the frozen nominal 1% thresholds

| Detector | Unseen % | FPR % | Precision % | AP |

| --- | --- | --- | --- | --- |

| Isolation Forest | 1.25 | 0.90 | 9.55 | 0.2796 |

| Deep autoencoder | 100.00 | 1.10 | 90.39 | 0.9953 |

| E-GraphSAGE | 100.00 | 11.04 | 49.40 | 0.9993 |

| Edge-only MLP | 98.67 | 1.22 | 89.45 | 0.9921 |

| Rewired E-GraphSAGE | 100.00 | 4.54 | 70.66 | 0.9999 |

Later traffic exposes a weakness that the primary-test recall does not reveal. E-GraphSAGE still detects every unseen flow in the supported families, but its mean FPR rises from 0.14% to 11.04%. Precision falls from 96.26% to 49.40%, even though AP remains 0.9993. The ranking is strong, but the earlier threshold transfers poorly. The autoencoder retains 100% unseen recall with 1.10% FPR; the rewired graph has 4.54% FPR. Changes in traffic context may contribute to these differences, but the context interventions in Section 7.9 investigate one component without identifying every source of temporal change.

![Figure 2 Primary and later-window behavior using frozen thresholds. The dashed line marks the nominal target, not a proven operational bound.](../../figures/calibration_transfer.png)

Figure 2 Primary and later-window behavior using frozen thresholds. The dashed line marks the nominal target, not a proven operational bound.

## 7.4 Threshold sensitivity and ranking

Table 6 Primary-test operating-point sensitivity

| Detector | Point | Unseen % | FPR % | F1 % |

| --- | --- | --- | --- | --- |

| Isolation Forest | FPR0.01 | 2.14 | 1.01 | 1.97 |

| Isolation Forest | FPR0.05 | 6.16 | 5.29 | 3.84 |

| Isolation Forest | Dev F1 | 68.42 | 16.65 | 20.60 |

| Deep autoencoder | FPR0.01 | 100.00 | 2.77 | 71.26 |

| Deep autoencoder | FPR0.05 | 100.00 | 7.20 | 48.92 |

| Deep autoencoder | Dev F1 | 98.11 | 0.05 | 98.94 |

| E-GraphSAGE | FPR0.01 | 100.00 | 0.14 | 98.02 |

| E-GraphSAGE | FPR0.05 | 100.00 | 2.59 | 72.94 |

| E-GraphSAGE | Dev F1 | 96.82 | 0.01 | 99.41 |

At the nominal 5% point, IF unseen recall increases to 6.16% with observed FPR 5.29%; the autoencoder and graph retain 100% unseen recall with FPRs 7.20% and 2.59%. The development F1 points reduce graph and autoencoder false alarms but also lower their unseen recall. IF gains recall by accepting a much larger false-alarm burden. These are independently development-derived thresholds, not a test-optimal trade-off. PR curves for the prespecified Exploits fold show all three seeds rather than a selected best run.

![Figure 3 Primary-test PR curves for the Exploits-held-out fold. Curves include known and unseen attacks; family-only AP is supplied separately in the results.](../../figures/precision_recall.png)

Figure 3 Primary-test PR curves for the Exploits-held-out fold. Curves include known and unseen attacks; family-only AP is supplied separately in the results.

## 7.5 Computational cost

Table 7 Fit and development-selection cost on the study CPU

| Detector | Mean seconds | SD seconds | Parameters |

| --- | --- | --- | --- |

| Isolation Forest | 0.49 | 0.08 | 200 trees |

| Deep autoencoder | 11.74 | 2.55 | 19,901 |

| E-GraphSAGE | 8.09 | 1.16 | 19,265 |

| Edge-only MLP | 2.57 | 0.43 | 9,665 |

| Rewired E-GraphSAGE | 8.16 | 1.21 | 19,265 |

Execution uses Python 3.14.6, PyTorch 2.14.0+cpu, scikit-learn 1.9.1, one CPU thread and no GPU. Timings include epoch checkpoint selection for neural models but exclude raw ingestion and transformer fitting. The cost files retain graph-construction and scoring times separately. These are single observed timings, not repeated hardware benchmarks or end-to-end deployment latency estimates. Small endpoint graphs make this experiment inexpensive; scaling to wider networks can change that cost substantially.

![Figure 4 Mean fit and selection time with SD across completed folds and model seeds. Variation includes execution conditions, not only stochastic model behavior.](../../figures/training_cost.png)

Figure 4 Mean fit and selection time with SD across completed folds and model seeds. Variation includes execution conditions, not only stochastic model behavior.

## 7.6 Descriptive uncertainty

Table 8 Exploits-held-out fold: descriptive 95% window-bootstrap FPR intervals (%) at the nominal 1% target

| Detector | Primary FPR interval | Later FPR interval |

| --- | --- | --- |

| Isolation Forest | 0.67 to 1.38 | 0.63 to 1.19 |

| Deep autoencoder | 1.45 to 4.49 | 0.73 to 1.55 |

| E-GraphSAGE | 0.00 to 0.52 | 1.77 to 23.15 |

| Edge-only MLP | 0.77 to 1.18 | 0.88 to 1.35 |

| Rewired E-GraphSAGE | 0.00 to 0.04 | 0.25 to 5.75 |

Table 8 reports one prespecified fold to make uncertainty in false alarms visible without treating overlapping family folds as independent repetitions. Intervals use the 2.5th and 97.5th percentiles of resampled-window FPR after averaging confusion counts over seeds. They describe the Exploits fold, whereas Tables 3 and 5 report four-family macro means. The supplementary window_bootstrap_intervals.csv supplies recall and FPR intervals, unseen-window support and valid-replicate counts for all eight folds, five detectors and both periods. Wide later-window intervals indicate heterogeneous false-alarm behavior across the small set of selected windows.

## 7.7 Post-review protocol and stronger baselines

The following experiments were specified after inspection of the original results and are exploratory. They preserve the original data, checkpoints and reported metrics. We added supervised random forests, benign-only nearest-neighbor novelty detection, an Isolation Forest sample-size sensitivity analysis, retrained feature-group ablations, fixed-checkpoint graph-context interventions, chronological split sensitivity and cross-dataset tabular transfer. These additions investigate the benchmark behavior; they are not evidence for a new detector architecture.

Random forests [21] use 200 trees and balanced bootstrap class weights. Leaf sizes 1, 10 and 50 are selected separately in each family fold and seed by known-attack development AP. Isolation Forest uses 200 trees with max_samples in 256, 2048 and 8192; selection minimizes the absolute deviation of benign development FPR from 1% using a training-benign rank threshold. This benign-only criterion never uses attack labels. kNN uses Euclidean distance to the closest transformed benign training row, with k fixed at 1, following distance-to-neighbor outlier scoring [22]. All final operating points use the separate benign calibration partition and strict score > threshold. We report three seeds, but kNN is deterministic and its repeated values provide no additional replication. These additions do not constitute an exhaustive search for each method.

Replay confirms that, within each seed, the original autoencoder and Isolation Forest have identical primary-test scores in all eight family folds. They represent three benign fits per detector with eight family-specific recall denominators, not eight independently held-out training experiments. We retain the historical 120 checkpoint files for traceability; their count must not be interpreted as 120 independent data replications. The revised benign baselines are explicitly fitted once per seed and reused across family evaluations.

Table 9 Added baselines: four-family macro means at nominal 1% benign calibration

| Detector | Primary unseen % | Primary FPR % | Later unseen % | Later FPR % |

| --- | --- | --- | --- | --- |

| Random forest | 100.00 | 0.36 | 100.00 | 0.33 |

| Selected IF | 6.43 | 0.96 | 14.11 | 1.13 |

| kNN | 100.00 | 2.64 | 100.00 | 2.20 |

The random forest provides a supervised tabular comparator for the graph and MLP. The Isolation Forest sweep checks whether increasing the subsample size changes the original weak operating point, while preserving benign-only model selection. Equal nominal calibration targets do not imply equal realized FPR. A poor observed result remains a result for the specified representation, search grid and selection criterion, rather than proof that the detector family is unsuitable.

## 7.8 Feature shortcuts and split sensitivity

For four supported family folds, we retrain a 100-tree random forest with leaf size 10 and seed 7 on all features, each feature group alone, and each group removed. Service features are protocol, application protocol and destination port. Temporal features are columns containing IAT, DURATION, SECOND or MILLISECONDS; other retained numeric attributes form the remaining group. Each variant fits its own benign-only transformer and calibration threshold. These are grouped retraining ablations of the tabular comparator, not feature importance claims for the graph or autoencoder.

Table 10 Retrained feature-group ablations: primary four-family macro means

| Feature view | Unseen % | FPR % |

| --- | --- | --- |

| All | 100.00 | 1.52 |

| Other only | 100.00 | 1.13 |

| Service only | 53.75 | 0.03 |

| Temporal only | 94.70 | 1.08 |

| Without other | 87.04 | 0.57 |

| Without service | 100.00 | 1.38 |

| Without temporal | 100.00 | 0.87 |

A sharper shortcut probe fits a balanced decision stump separately on each retained raw numeric column, using seed 7, a benign-training median for missing values, and a single split. The feature is selected only by known-attack development AP within each supported family fold; ties retain the fixed source-column order. All four folds select MIN_TTL with a split at 61. At a separately calibrated nominal 1% point, the stump achieves 100.00% primary unseen recall and 0.00% primary FPR. Later macro recall is 99.26% with 0.02% FPR. Thus one TTL attribute can reproduce the saturated primary detection result without graph structure or deep representation learning. TTL is affected by endpoints and routing; this diagnostic supports a laboratory-signature interpretation but does not establish a causal mechanism or generalize the rule to other networks. Selected stumps are independently refitted and their leaf scores hand-evaluated during verification.

Three new label-independent 5% complete-window selections use seeds 20261208, 20261209 and 20261210. Each receives a chronological 55/15/15/15 split and a separately shuffled grouped-random split. We repeat the crossing-flow exclusion and cross-partition exact-feature purge for every design. A fixed 100-tree, leaf-size-10 random forest with seed 7 is fitted in four family-exclusion folds; calibration remains separate. Neither primary nor later test performance selects this configuration. These sensitivity runs do not repeat all neural architectures, and selections may overlap.

Table 11 Fresh-window split sensitivity: random-forest four-family macro means

| Design | Selection seed | Unseen % | FPR % |

| --- | --- | --- | --- |

| Chronological | 20261208 | 100.00 | 0.59 |

| Chronological | 20261209 | 98.82 | 0.04 |

| Chronological | 20261210 | 100.00 | 0.92 |

| Grouped random | 20261208 | 100.00 | 0.98 |

| Grouped random | 20261209 | 100.00 | 0.27 |

| Grouped random | 20261210 | 100.00 | 0.59 |

Across the six designs, 2 test flows have both endpoints absent from their training hosts. This strict host-novelty diagnostic shows why window separation alone cannot establish host-disjoint generalization. Endpoint addresses are not authenticated attacker or campaign identities. The package has no campaign annotation that would justify claiming a campaign-disjoint evaluation; that requirement remains unresolved. The full raw CSV was independently recounted and its SHA-256 rechecked during these runs.

## 7.9 Graph-context interventions and oracle recalibration

For each of four supported folds and three saved graph seeds, we freeze the checkpoint and its original benign calibration threshold. We score calibration and later windows with observed context, all attack edges removed, and attack context thinned toward the calibration attack prevalence. Every benign row is retained and paired by row ID across interventions. Thinning uses five fixed random seeds and caps the attack count at the available count in each window; it cannot increase a sparse window to the target prevalence. Context removal uses ground-truth labels and jointly changes graph degree and size. It is an oracle diagnostic of score sensitivity, not a deployable preprocessing method or complete causal explanation of temporal shift.

Table 12 Fixed-checkpoint benign FPR (%) under graph-context interventions

| Context | Calibration | Later |

| --- | --- | --- |

| Observed | 0.89 | 11.04 |

| Prevalence matched | 0.89 | 11.04 |

| Benign only | 0.89 | 11.03 |

With every attack edge removed, later-window FPR is 11.03%, compared with 11.04% under observed context. This paired comparison quantifies a context effect for these checkpoints and windows. Any residual false alarms cannot be explained by the mere presence of attack edges. Matching the global target does not guarantee matching endpoint-conditional mixtures or topology.

Table 13 Later-window graph calibration: four-family, three-seed means

| Threshold rule | FPR % | Unseen recall % |

| --- | --- | --- |

| Fixed | 11.04 | 100.00 |

| Oracle rolling | 11.71 | 100.00 |

The tested rolling rule does not improve the observed false-alarm burden: FPR changes from 11.04% under the fixed threshold to 11.71% under oracle rolling calibration. Its unseen recall is 100.00%. This is a negative result for this four-batch rule, not evidence that adaptation in general fails. Similarly, the small FPR change after removing attack context rejects a simple attack-presence explanation without isolating benign feature shift from changes in benign graph structure.

Oracle rolling recalibration begins with the original benign calibration pool. Before scoring each later window, it computes the 1% rank threshold from the preceding four available benign score batches; the initial calibration batch counts as one batch until four later batches exist. Only after a window is scored are its verified benign scores appended. No current or future label chooses that window's threshold. This establishes time ordering but assumes immediate, error-free benign labels and reuses jointly computed offline graph scores. It does not establish a distribution-free guarantee, label-free adaptation or robustness to poisoned feedback.

## 7.10 Cross-dataset tabular transfer

We acquired official NF-ToN-IoT and NF-CSE-CIC-IDS2018 NetFlow V1 archives from the University of Queensland [13,16]. Their older schema lacks the V3 temporal fields. We therefore refit tabular random forests and Isolation Forests using only the shared attributes: L4_DST_PORT, PROTOCOL, L7_PROTO, IN_BYTES, IN_PKTS, OUT_BYTES, OUT_PKTS, TCP_FLAGS, FLOW_DURATION_MILLISECONDS. Source fitting and source thresholds use the original UNSW V3 training and benign calibration partitions. The random forest uses 200 trees, leaf size 10 and balanced weights; Isolation Forest uses 200 trees and max_samples 2048. Three source seeds are scored on both targets without target-based configuration selection. No equivalence of family names across datasets is assumed.

Each target is sampled by a fixed 5% row-ID hash independent of labels. Exact modeled-feature duplicates and overlaps with the source benchmark are removed before assigning row IDs divisible by five to a target calibration subset and all others to the target test. This assignment is not chronological. Source-threshold transfer and an explicitly oracle target-benign recalibration are reported separately; target test rows fit neither transformer nor threshold. These are binary cross-capture tests, not additional graph-family folds.

Table 14 External target support after sampling and exact-feature exclusions

| Target V1 dataset | Full rows | Test rows | Test attacks |

| --- | --- | --- | --- |

| NF-ToN-IoT | 1,379,274 | 35,643 | 26,951 |

| NF-CSE-CIC-IDS2018 | 8,392,401 | 163,232 | 6,152 |

Table 15 Cross-dataset tabular transfer: three-source-seed means

| Target | Detector | Calibration | Recall % | FPR % | AP |

| --- | --- | --- | --- | --- | --- |

| NF-CSE-CIC-IDS2018 | Isolation Forest | Oracle target | 1.74 | 0.98 | 0.0524 |

| NF-CSE-CIC-IDS2018 | Isolation Forest | Source | 6.72 | 17.26 | 0.0524 |

| NF-CSE-CIC-IDS2018 | Random forest | Oracle target | 0.06 | 0.83 | 0.0282 |

| NF-CSE-CIC-IDS2018 | Random forest | Source | 99.15 | 99.19 | 0.0282 |

| NF-ToN-IoT | Isolation Forest | Oracle target | 0.00 | 0.75 | 0.5984 |

| NF-ToN-IoT | Isolation Forest | Source | 3.67 | 21.50 | 0.5984 |

| NF-ToN-IoT | Random forest | Oracle target | 0.14 | 0.74 | 0.5968 |

| NF-ToN-IoT | Random forest | Source | 99.39 | 96.65 | 0.5968 |

The random forest's target AP is below the retained target attack prevalence in both captures. The external failure therefore includes loss of useful ranking, not merely a score offset that an oracle target threshold can remove. AP is calculated on the deduplicated target test mixture; its prevalence differs from the raw capture counts.

The external tests measure transfer to different captures with a reduced feature space. They cannot establish graph transfer, temporal-feature robustness or independence from every laboratory shortcut. Target sampling, feature deduplication and the source training sample affect the estimand. Exact exclusions and per-flow scores are retained so that the rates can be audited. Public code hosting, additional modern graph baselines and independent campaign annotations remain future work.

## 8 Discussion and limitations

The one-feature TTL result changes the interpretation of the saturated primary recall: endpoint-associated traffic signatures suffice for this sample, so deep or graph representation learning is unnecessary to reach that result. The new supervised random forest provides a stronger architecture comparator, and the benign-only kNN result shows that saturation is not unique to known-attack supervision. Cross-capture tabular transfer fails despite this within-capture success. These observations support an audit of benchmark specificity rather than a claim of a broadly capable unseen-attack detector.

The dataset was generated in a laboratory environment and contains repeated communication patterns. Family exclusion does not remove shared attacker hosts, related payload effects or attribute signatures between known and unseen families. The group split prevents direct window overlap and exact modeled-attribute duplication, but campaign metadata are unavailable. Correlated events and near-duplicate behaviors can remain. The primary sample after purging differs from full-dataset prevalence, and IP-endpoint graph construction can retain environment-specific information even without an IP embedding table.

A descriptive audit of the primary test finds only 20 to 34 IP nodes per window, with a mean of 24.2. None of its 1,099 directed endpoint-pair/window groups mixes benign and attack labels. The endpoint-only graph head assigns the same score to parallel flows sharing a directed endpoint pair within one window, even when their attributes differ; their attributes influence the collective node representation. This property and the limited endpoint diversity constrain the interpretation of near-perfect classification. The audit does not change model inputs or prove that the complete raw dataset has the same label purity.

External validity remains the main limitation. The primary neural comparison uses one dataset and one group split. The revision adds three fresh window selections, two split designs and two external captures for tabular models; it does not repeat the graph architecture on independent captures. Rare families still have too few examples for broad conclusions, and Analysis cannot be evaluated on the original primary test. Model seeds measure variation on fixed data, while the principal family folds share test flows. The bootstrap intervals are conditional on those observations, and perfect observed recall can produce a degenerate interval.

The supervised graph model has access to known attack labels that the anomaly detectors do not receive. Comparisons should therefore be read within supervision categories. Rewiring tests only part of the structural contribution. The new fixed-checkpoint context interventions isolate score sensitivity to removing attack edges while preserving the benign flows, but jointly change graph size, degrees and mixture. They do not identify the cause of every temporal score shift or establish campaign-independent detection.

These findings motivate monitoring benign score distributions and testing recalibration on separately acquired traffic. Recalibration would need to account for uncertain labels and attacks within the adaptation data. Concept-drift research offers relevant adaptation frameworks [17], but an increase in FPR alone does not establish a change in the input-label relationship. Independent captures and session-level splits would help distinguish environmental effects from recurring benchmark patterns [4,5].

## 9 Conclusion

A development-selected single MIN_TTL split reproduces 100% supported-family primary recall with zero observed false alarms on the retained NF-UNSW-NB15-v3 sample. Random forest and kNN also saturate this primary recall measure. Added chronological random-forest runs retain high within-capture recall, but common-feature transfer to two external captures produces 96.65% to 99.19% mean benign false alarms at source thresholds. Oracle target recalibration trades false-alarm reduction for a collapse in recall, while target ranking is poor. For the original graph checkpoints, removing attack context barely changes the later-window FPR, and the tested oracle rolling rule worsens it. The contribution is an auditable account of benchmark-specific separation and transfer failure. It does not establish broad unseen-attack detection, campaign-disjoint generalization or external graph validity.

## Data and code availability

NF-UNSW-NB15-v3 is available from the University of Queensland [13]; its temporal extension and underlying data lineage are documented in [12,15,16]. The accompanying research package contains acquisition scripts, source-data checksums, selected-flow and exclusion manifests, configurations, source code, 120 trained checkpoints, per-flow scores, all 720 metric rows and plotting scripts. Supplementary result files provide family-specific AP, window-bootstrap intervals and paired topology comparisons. Dataset reuse remains subject to the displayed commercial-use restriction. The adapted E-GraphSAGE reference code is attributed to its Apache-2.0 repository [8]. The revision adds checkpointed tabular baselines, official external archive checksums, per-flow transfer scores, split sensitivity, context interventions and verification of 640 additional metric rows. Verification scripts preserve round-trip floating-point score precision. All 168 context interventions are replayed, all 28 feature ablations are refitted, and the four selected TTL stumps have separately checked leaf scores. These software checks do not constitute independent laboratory replication.

## AI assistance disclosure

OpenAI Codex was used to assist with implementation, manuscript drafting, literature checking and editorial revision. This assistance does not constitute independent validation of the scientific interpretation. Responsibility for the results, source attribution and submission rests with the named human authors.

## References

[1] F. T. Liu, K. M. Ting and Z.-H. Zhou. Isolation Forest. IEEE ICDM, pp. 413-422, 2008. DOI 10.1109/ICDM.2008.17. https://cs.nju.edu.cn/zhouzh/zhouzh.files/publication/icdm08b.pdf

[2] H. Hindy, R. Atkinson, C. Tachtatzis, J.-N. Colin, E. Bayne and X. Bellekens. Utilising Deep Learning Techniques for Effective Zero-Day Attack Detection. Electronics 9, 1684, 2020. DOI 10.3390/electronics9101684. https://strathprints.strath.ac.uk/74246/

[3] W. W. Lo, S. Layeghy, M. Sarhan, M. Gallagher and M. Portmann. E-GraphSAGE: A Graph Neural Network based Intrusion Detection System for IoT. IEEE/IFIP NOMS, 2022. DOI 10.1109/NOMS54207.2022.9789878. https://arxiv.org/abs/2103.16329

[4] R. Sommer and V. Paxson. Outside the Closed World: On Using Machine Learning for Network Intrusion Detection. IEEE Symposium on Security and Privacy, pp. 305-316, 2010. DOI 10.1109/SP.2010.25. https://doi.org/10.1109/SP.2010.25

[5] D. Arp, E. Quiring, F. Pendlebury, A. Warnecke, F. Pierazzi, C. Wressnegger, L. Cavallaro and K. Rieck. Dos and Don'ts of Machine Learning in Computer Security. 31st USENIX Security Symposium, pp. 3971-3988, 2022. https://www.usenix.org/conference/usenixsecurity22/presentation/arp

[6] Y. Mirsky, T. Doitshman, Y. Elovici and A. Shabtai. Kitsune: An Ensemble of Autoencoders for Online Network Intrusion Detection. NDSS, 2018. https://arxiv.org/abs/1802.09089

[7] W. L. Hamilton, R. Ying and J. Leskovec. Inductive Representation Learning on Large Graphs. NeurIPS 30, 2017. https://arxiv.org/abs/1706.02216

[8] W. W. Lo. E-GraphSAGE reference implementation. Public GitHub repository, Apache-2.0 license. Accessed 30 September 2026. https://github.com/waimorris/E-GraphSAGE

[9] E. Caville, W. W. Lo, S. Layeghy and M. Portmann. Anomal-E: A Self-Supervised Network Intrusion Detection System based on Graph Neural Networks. Knowledge-Based Systems 258, 110030, 2022. DOI 10.1016/j.knosys.2022.110030. https://arxiv.org/abs/2207.06819

[10] E. Li, Z. Shang, O. Gungor and T. Rosing. SAFE: Self-Supervised Anomaly Detection Framework for Intrusion Detection. AAAI-25 AICS workshop, 2025. https://arxiv.org/abs/2502.07119

[11] L. Guerra, T. Chapuis, G. Duc, P. Mozharovskyi and V.-T. Nguyen. Self-Supervised Learning of Graph Representations for Network Intrusion Detection. NeurIPS 38, 2025. https://papers.nips.cc/paper_files/paper/2025/hash/9ddb13ae9150f99298065d889f951014-Abstract-Conference.html

[12] M. Luay, S. Layeghy, N. Noorbin, M. Sarhan, G. Kulatilleke, N. Moustafa and M. Portmann. Time Matters: Temporal NetFlow Features for ML-Based Network Intrusion Detection. IEEE Access 14, pp. 66899-66913, 2026. DOI 10.1109/ACCESS.2026.3688204. https://ieeexplore.ieee.org/document/11498288/

[13] University of Queensland. ML-Based NIDS Datasets and NF-UNSW-NB15-v3 open-access delivery record. Accessed 30 September 2026. https://staff.itee.uq.edu.au/marius/NIDS_datasets/

[14] A. N. Angelopoulos and S. Bates. A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification. arXiv 2107.07511, version 6, 2022. https://arxiv.org/abs/2107.07511

[15] N. Moustafa and J. Slay. UNSW-NB15: a comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set). IEEE MilCIS, pp. 1-6, 2015. DOI 10.1109/MilCIS.2015.7348942. https://research.unsw.edu.au/projects/unsw-nb15-dataset

[16] M. Sarhan, S. Layeghy, N. Moustafa and M. Portmann. NetFlow Datasets for Machine Learning-Based Network Intrusion Detection Systems. Big Data Technologies and Applications, pp. 117-135, 2021. DOI 10.1007/978-3-030-72802-1_9. https://arxiv.org/abs/2011.09144

[17] J. Gama, I. Zliobaite, A. Bifet, M. Pechenizkiy and A. Bouchachia. A Survey on Concept Drift Adaptation. ACM Computing Surveys 46(4), Article 44, pp. 1-37, 2014. DOI 10.1145/2523813. https://repositorio.inesctec.pt/handle/123456789/5370

[18] scikit-learn developers. IsolationForest API documentation, version 1.9.1. Accessed 3 October 2026. https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html

[19] D. P. Kingma and J. Ba. Adam: A Method for Stochastic Optimization. ICLR, 2015. https://arxiv.org/abs/1412.6980

[20] T. Saito and M. Rehmsmeier. The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets. PLOS ONE 10(3), e0118432, 2015. DOI 10.1371/journal.pone.0118432. https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432

[21] L. Breiman. Random Forests. Machine Learning 45, pp. 5-32, 2001. DOI 10.1023/A:1010933404324. https://doi.org/10.1023/A:1010933404324

[22] S. Ramaswamy, R. Rastogi and K. Shim. Efficient Algorithms for Mining Outliers from Large Data Sets. ACM SIGMOD, pp. 427-438, 2000. DOI 10.1145/335191.335437. https://doi.org/10.1145/335191.335437