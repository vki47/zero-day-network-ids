# Calibration Transfer and Topology Controls for Unseen Network Intrusion Detection

A comparative study of E-GraphSAGE, deep autoencoder and Isolation Forest

Vignesh Suresh and Rithish Kumaran J

## Abstract

High recall of a withheld attack family does not establish that an intrusion detector will maintain its false-alarm behavior in later traffic. We compare E-GraphSAGE, a deep autoencoder and Isolation Forest on the actual NF-UNSW-NB15-v3 dataset, with an edge-only supervised classifier and a separately trained rewired-graph control. A label-independent selection of complete one-minute windows and documented purges yields 93,703 flows. Eight attack-family exclusion folds are executed over three model seeds; four families with at least 20 primary-test examples form the main summary. At a nominal 1% benign rank-calibration target, mean unseen recall is 100.00% for E-GraphSAGE and 100.00% for the autoencoder, compared with 2.14% for Isolation Forest. Observed primary-test false-positive rates are 0.14%, 2.77% and 1.01%, respectively. E-GraphSAGE retains 100% mean unseen recall in later windows but its false-positive rate rises to 11.04%. The rewired control also reaches 100% unseen recall, so the original endpoint relations are not necessary for this result. The study contributes reproducible empirical evidence about calibration transfer and the interpretation of topology controls, rather than a new algorithm or verified real-world zero-day discovery. All results are backed by saved scores and replayed checkpoints.

Keywords: unseen attack families; E-GraphSAGE; autoencoder; Isolation Forest; NetFlow; calibration transfer; topology ablation.

## 1 Introduction

An intrusion model can encounter malicious behavior that belongs to an attack category absent from its training labels. Such category exclusion is a useful benchmark test, but it differs from discovering a previously unknown software vulnerability. We use unseen attack to mean a dataset family excluded from fitting, checkpoint selection and threshold calibration. Related traffic from other families may still share features or endpoints with that family. The experimental question is consequently generalization across labels within a retained benchmark sample, not identification of a new exploit.

The three selected methods represent different learning choices. Isolation Forest isolates unusual attribute vectors [1]. A reconstruction autoencoder models benign attribute structure, with earlier work already applying autoencoders to zero-day-labelled intrusion tasks [2]. E-GraphSAGE uses flow attributes in neighborhood aggregation to classify graph edges [3]. Because its intended form learns from known attack labels, a direct three-method ranking combines architectural and supervision differences. We therefore add a supervised edge-only MLP and a rewired version of the graph model to interpret the graph result.

The study asks three questions. First, how does unseen-family recall differ at an identical nominal benign calibration target? Second, does that operating point transfer to chronologically later selected windows? Third, is high graph recall dependent on the original endpoint relations? We report original topology, randomized endpoint relations and tabular supervision on the same final observations. The contributions are the executed comparison, the dataset and exclusion audit, and the negative evidence against attributing all high graph recall to relational information. No claim of worldwide methodological priority is made.

## 2 Related work and research position

Operational intrusion detection requires more than a favorable benchmark score. Sommer and Paxson identify variability of benign traffic, the cost of errors and the difficulty of realistic evaluation as persistent obstacles [4]. Arp et al. document evaluation pitfalls across security machine learning, including biased samples and leakage [5]. These concerns motivate our explicit exclusion audit, separate calibration partition and later-window evaluation; they do not imply that the retained benchmark sample reproduces operational traffic.

Benign reconstruction is an established detection approach. Kitsune uses an ensemble of autoencoders for online network anomaly detection [6], while Hindy et al. investigate deep learning for zero-day-labelled attack detection [2]. Our single dense autoencoder is a tabular baseline with offline scoring and differs from Kitsune in both representation and deployment setting. Its strong withheld-family recall is therefore interpreted as an empirical baseline result, not a new reconstruction method.

GraphSAGE introduced inductive neighborhood aggregation for graph representations [7]. E-GraphSAGE extends graph learning to flow-based edge classification [3]; its public reference code supplies the edge-message and node-update pattern used here [8]. Our smaller implementation preserves this pattern while changing hidden width, graph boundaries and full-neighborhood processing. It is an adaptation for this experiment, not a new graph algorithm or an exact replication of the original hyperparameters.

Graph-based novelty and anomaly detection also have substantial prior work. Anomal-E learns self-supervised edge representations from flow attributes and graph structure [9]. SAFE uses masked reconstruction before novelty detection [10]. GraphIDS jointly develops local graph representations and reconstruction for intrusion detection [11]. These studies limit any claim that combining graph representations with anomaly detection is inherently new. We do not compare their published scores with our tables because datasets, feature versions, supervision and partitions differ.

NetFlow v3 adds temporal information to the standardized flow representation, and its dataset paper motivates scrutiny of evaluation over time [12]. The official UQ distribution provides the actual CSV and feature descriptions used here [13]. Rank-based calibration has a separate established statistical foundation [14]. Our research position is therefore empirical: strong family recall is evaluated alongside false alarms, chronological transfer and topology controls. The targeted review establishes close prior work, but it is not an exhaustive systematic search proving that this exact study is unprecedented.

The data lineage begins with UNSW-NB15 [15], followed by the NetFlow conversion of multiple intrusion datasets [16] and the temporal v3 extension [12]. These versions have different feature sets and record counts and cannot be treated as interchangeable benchmarks. Concept-drift research distinguishes changes in the data distribution from changes in the input-label relationship [17]. We measure threshold-transfer failure, but do not establish a particular type of concept drift or evaluate a drift-adaptation algorithm.

## 3 Dataset acquisition and audit

The official archive was acquired on 30 September 2026. The CSV has 2,365,424 records, 53 input fields and two label fields. We counted 2,237,731 benign and 127,693 attack flows. Binary and multiclass labels agree on every row. The CSV SHA-256 is 4ebb97bd74412d566137d95a6fc3ffd8f374f1cf8cfe204d007848e7a668f9b5. The dataset supplied by the authors matches that hash. The unchanged CSV, archive metadata and downloaded feature descriptions are retained in the research package.

The official website reports 127,639 attack rows, whereas summing the audited CSV attack labels gives 127,693. Its listed Analysis, Backdoor and Shellcode counts differ from the CSV counts. Table 1 reports the labels as actually distributed in the CSV; we did not relabel records to match the webpage. The download page describes permitted reuse with a commercial-use restriction. That statement is recorded as the displayed license condition, not converted into an unrestricted license.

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

The categorical blocks are reconstructed as real-valued outputs under the same squared-error objective as standardized numeric fields. No categorical likelihood model or calibrated per-feature weighting is claimed. AE and IF receive identical benign training records in every exclusion fold; their repeated fold measurements consequently describe the same fitted one-class detector evaluated against different definitions of unseen family.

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

We replayed all 120 trained checkpoints on the primary test and verified every saved score within numerical tolerance. Independent arithmetic recomputed all 720 confusion matrices, AP values and nominal benign rank thresholds. Graph checks confirm label-independent construction, invariance to consistent node relabeling, score dependence on attributes, degree preservation under rewiring, and agreement with hand-computed incoming means. The package retains configurations, histories, checkpoints, exclusions and per-flow scores.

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

E-GraphSAGE and the autoencoder detect every primary-test unseen record in the four supported folds across all seeds. Their observed false alarms differ substantially: E-GraphSAGE has 0.14% mean FPR and the autoencoder 2.77%. Isolation Forest detects only 2.14% of unseen records at 1.01% FPR. These results describe this selected split, not universal relative quality. The test has 362 attacks among 10,905 flows, so even small FPR differences substantially affect precision. AP remains high for the reconstruction and supervised detectors, while IF has mean AP 0.0907.

Table 4 Primary-test unseen recall mean and seed SD in percent

| Family | n | IF | AE | E-SAGE |

| --- | --- | --- | --- | --- |

| Exploits | 97 | 0.34 (0.60) | 100.00 (0.00) | 100.00 (0.00) |

| Fuzzers | 174 | 0.57 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

| Generic | 33 | 6.06 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

| Reconnaissance | 42 | 1.59 (1.37) | 100.00 (0.00) | 100.00 (0.00) |

| DoS | 11 | 6.06 (5.25) | 100.00 (0.00) | 100.00 (0.00) |

| Backdoor | 1 | 0.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

| Shellcode | 3 | 0.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

| Worms | 1 | 0.00 (0.00) | 100.00 (0.00) | 100.00 (0.00) |

Table 4 keeps sparse families visible. A correct decision on the single Backdoor or Worms test example gives 100% empirical recall, but cannot establish reliable family detection. Analysis is omitted from measured recall because its test denominator is zero. The complete result CSVs retain fold and seed detail for both controls and every operating point.

![Figure 1 Unseen-family recall at nominal 1% calibration FPR. Denominators and sparse-family flags are shown. Controls share each fold's final observations.](../figures/family_recall.png)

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

E-GraphSAGE retains 100% unseen recall but its mean benign FPR changes from 0.14% to 11.04%. Its mean precision falls from 96.26% to 49.40% despite later-window AP of 0.9993. Ranking and a fixed operating point therefore tell different stories. The autoencoder remains at 100% unseen recall and has later FPR 1.10%, while rewiring has 4.54% FPR. The observations are consistent with calibration sensitivity to traffic context; the experiment does not isolate the precise cause of the shift.

![Figure 2 Primary and later-window behavior using frozen thresholds. The dashed line marks the nominal target, not a proven operational bound.](../figures/calibration_transfer.png)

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

![Figure 3 Primary-test PR curves for the Exploits-held-out fold. Curves include known and unseen attacks; family-only AP is supplied separately in the results.](../figures/precision_recall.png)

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

![Figure 4 Mean fit and selection time with SD across completed folds and model seeds. Variation includes execution conditions, not only stochastic model behavior.](../figures/training_cost.png)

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

## 8 Discussion and limitations

The main scientific result is the separation of label-family recall, threshold transfer and dependence on original topology. Perfect recall on supported families is possible for a benign reconstruction model and for graphs whose original endpoint relations have been disrupted. At the same time, high graph AP can coexist with a large later false-alarm rate at a threshold chosen on earlier benign windows. Reporting only a high recall or ranking score would hide the operationally relevant instability.

The dataset was generated in a laboratory environment and contains repeated communication patterns. Family exclusion does not remove shared attacker hosts, related payload effects or attribute signatures between known and unseen families. The group split prevents direct window overlap and exact modeled-attribute duplication, but campaign metadata are unavailable. Correlated events and near-duplicate behaviors can remain. The primary sample after purging differs from full-dataset prevalence, and IP-endpoint graph construction can retain environment-specific information even without an IP embedding table.

A descriptive audit of the primary test finds only 20 to 34 IP nodes per window, with a mean of 24.2. None of its 1,099 directed endpoint-pair/window groups mixes benign and attack labels. The endpoint-only graph head assigns the same score to parallel flows sharing a directed endpoint pair within one window, even when their attributes differ; their attributes influence the collective node representation. This property and the limited endpoint diversity constrain the interpretation of near-perfect classification. The audit does not change model inputs or prove that the complete raw dataset has the same label purity.

Only one complete-window selection, one group split and one dataset are evaluated. The later selected windows provide a chronological stress comparison, not an independent external network or a second dataset. Rare-family support is insufficient for general statements, and Analysis is not evaluated in the primary test. Seeds measure model variation on the same data; the four principal folds share observations. The high-recall bootstrap intervals can be degenerate and must not be mistaken for guarantees. These constraints limit the conclusions to the documented retained data.

Supervision differs by design. The graph classifier sees known attacks whereas the anomaly detectors do not, and the MLP is a partial control rather than an equal-parameter architecture match. The rewiring preserves several structural statistics and changes edge pairing, so it does not isolate every relational mechanism. Full-window graph inference also includes the target flow and other simultaneous flows in message passing; its score distribution depends on that context. Temporal transfer can reflect benign attribute change, graph context, class mixture or combinations of those factors. The study cannot assign a unique causal explanation.

The observed loss of threshold transfer motivates monitoring benign score distributions and testing recalibration on separately acquired traffic. Such monitoring must account for uncertain labels and possible attacks in the adaptation data; this study does not establish a safe recalibration policy. The concept-drift literature provides adaptation frameworks [17], but a change in FPR alone does not identify whether the input-label relationship has changed. Independently captured traffic and capture/session-level splits would be needed to test external validity and distinguish environmental effects from shared benchmark patterns [4,5].

## 9 Conclusion

We completed the three selected detectors and two interpretation controls on actual NF-UNSW-NB15-v3 data, executing eight estimable family-exclusion folds over three seeds. E-GraphSAGE and the autoencoder attain 100% mean unseen recall on four supported primary-test families at nominal 1% benign rank thresholds. Isolation Forest attains 2.14%. Those thresholds yield different observed false-alarm rates, and E-GraphSAGE's later-window FPR rises to 11.04% despite strong ranking. Matching recall after rewiring prevents attributing the result to the original endpoint relations alone. The saved data audits, models and per-flow predictions make these findings reproducible, while the sample, event-dependence and supervision limits define the scope of the evidence.

## Data and code availability

NF-UNSW-NB15-v3 is available from the University of Queensland [13]; its temporal extension and underlying data lineage are documented in [12,15,16]. The accompanying research package contains acquisition scripts, source-data checksums, selected-flow and exclusion manifests, configurations, source code, 120 trained checkpoints, per-flow scores, all 720 metric rows and plotting scripts. Supplementary result files provide family-specific AP, window-bootstrap intervals and paired topology comparisons. Dataset reuse remains subject to the displayed commercial-use restriction. The adapted E-GraphSAGE reference code is attributed to its Apache-2.0 repository [8].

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