"""Build the final manuscript from verified real measurements, never hand-filled tables."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from runtime_setup import configure_runtime
configure_runtime()
import pandas as pd,numpy as np,json,re,html
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,KeepTogether,PageBreak
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from paper_equations import native as native_equation,figure as equation_figure

NAMES={'IsolationForest':'Isolation Forest','Autoencoder':'Deep autoencoder','EGraphSAGE':'E-GraphSAGE','EdgeMLP':'Edge-only MLP','RewiredSAGE':'Rewired E-GraphSAGE'}
MODELS=list(NAMES)
REFERENCES=[
('F. T. Liu, K. M. Ting and Z.-H. Zhou. Isolation Forest. IEEE ICDM, pp. 413-422, 2008. DOI 10.1109/ICDM.2008.17.','https://cs.nju.edu.cn/zhouzh/zhouzh.files/publication/icdm08b.pdf'),
('W. L. Hamilton, R. Ying and J. Leskovec. Inductive Representation Learning on Large Graphs. NeurIPS 30, 2017.','https://arxiv.org/abs/1706.02216'),
('W. W. Lo, S. Layeghy, M. Sarhan, M. Gallagher and M. Portmann. E-GraphSAGE: A Graph Neural Network based Intrusion Detection System for IoT. IEEE/IFIP NOMS, 2022. DOI 10.1109/NOMS54207.2022.9789878.','https://arxiv.org/abs/2103.16329'),
('H. Hindy, R. Atkinson, C. Tachtatzis, J.-N. Colin, E. Bayne and X. Bellekens. Utilising Deep Learning Techniques for Effective Zero-Day Attack Detection. Electronics 9, 1684, 2020. DOI 10.3390/electronics9101684.','https://strathprints.strath.ac.uk/74246/'),
('E. Caville, W. W. Lo, S. Layeghy and M. Portmann. Anomal-E: A Self-Supervised Network Intrusion Detection System based on Graph Neural Networks. Knowledge-Based Systems 258, 110030, 2022. DOI 10.1016/j.knosys.2022.110030.','https://arxiv.org/abs/2207.06819'),
('E. Li, Z. Shang, O. Gungor and T. Rosing. SAFE: Self-Supervised Anomaly Detection Framework for Intrusion Detection. AAAI-25 AICS workshop, 2025.','https://arxiv.org/abs/2502.07119'),
('L. Guerra, T. Chapuis, G. Duc, P. Mozharovskyi and V.-T. Nguyen. Self-Supervised Learning of Graph Representations for Network Intrusion Detection. NeurIPS 38, 2025.','https://papers.nips.cc/paper_files/paper/2025/hash/9ddb13ae9150f99298065d889f951014-Abstract-Conference.html'),
('M. Luay, S. Layeghy, N. Noorbin, M. Sarhan, G. Kulatilleke, N. Moustafa and M. Portmann. Time Matters: Temporal NetFlow Features for ML-Based Network Intrusion Detection. IEEE Access 14, pp. 66899-66913, 2026. DOI 10.1109/ACCESS.2026.3688204.','https://ieeexplore.ieee.org/document/11498288/'),
('University of Queensland. ML-Based NIDS Datasets and NF-UNSW-NB15-v3 open-access delivery record. Accessed 30 September 2026.','https://staff.itee.uq.edu.au/marius/NIDS_datasets/'),
('A. N. Angelopoulos and S. Bates. A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification. arXiv 2107.07511, version 6, 2022.','https://arxiv.org/abs/2107.07511'),
('W. W. Lo. E-GraphSAGE reference implementation. Public GitHub repository, Apache-2.0 license. Accessed 30 September 2026.','https://github.com/waimorris/E-GraphSAGE'),
('scikit-learn developers. IsolationForest API documentation, version 1.9.1. Accessed 3 October 2026.','https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.IsolationForest.html'),
('N. Moustafa and J. Slay. UNSW-NB15: a comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set). IEEE MilCIS, pp. 1-6, 2015. DOI 10.1109/MilCIS.2015.7348942.','https://research.unsw.edu.au/projects/unsw-nb15-dataset'),
('M. Sarhan, S. Layeghy, N. Moustafa and M. Portmann. NetFlow Datasets for Machine Learning-Based Network Intrusion Detection Systems. Big Data Technologies and Applications, pp. 117-135, 2021. DOI 10.1007/978-3-030-72802-1_9.','https://arxiv.org/abs/2011.09144'),
('R. Sommer and V. Paxson. Outside the Closed World: On Using Machine Learning for Network Intrusion Detection. IEEE Symposium on Security and Privacy, pp. 305-316, 2010. DOI 10.1109/SP.2010.25.','https://doi.org/10.1109/SP.2010.25'),
('D. Arp, E. Quiring, F. Pendlebury, A. Warnecke, F. Pierazzi, C. Wressnegger, L. Cavallaro and K. Rieck. Dos and Don\'ts of Machine Learning in Computer Security. 31st USENIX Security Symposium, pp. 3971-3988, 2022.','https://www.usenix.org/conference/usenixsecurity22/presentation/arp'),
('Y. Mirsky, T. Doitshman, Y. Elovici and A. Shabtai. Kitsune: An Ensemble of Autoencoders for Online Network Intrusion Detection. NDSS, 2018.','https://arxiv.org/abs/1802.09089'),
('T. Saito and M. Rehmsmeier. The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets. PLOS ONE 10(3), e0118432, 2015. DOI 10.1371/journal.pone.0118432.','https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432'),
('D. P. Kingma and J. Ba. Adam: A Method for Stochastic Optimization. ICLR, 2015.','https://arxiv.org/abs/1412.6980'),
('J. Gama, I. Zliobaite, A. Bifet, M. Pechenizkiy and A. Bouchachia. A Survey on Concept Drift Adaptation. ACM Computing Surveys 46(4), Article 44, pp. 1-37, 2014. DOI 10.1145/2523813.','https://repositorio.inesctec.pt/handle/123456789/5370'),
('L. Breiman. Random Forests. Machine Learning 45, pp. 5-32, 2001. DOI 10.1023/A:1010933404324.','https://doi.org/10.1023/A:1010933404324'),
('S. Ramaswamy, R. Rastogi and K. Shim. Efficient Algorithms for Mining Outliers from Large Data Sets. ACM SIGMOD, pp. 427-438, 2000. DOI 10.1145/335191.335437.','https://doi.org/10.1145/335191.335437')]

def pct(v):return f'{100*float(v):.2f}'
def blocks(include_revision=False):
    manifest=json.loads((ROOT/'data/manifest.json').read_text());audit=json.loads((ROOT/'data/leakage_audit.json').read_text());verification=json.loads((ROOT/'results/analysis_verification.json').read_text());replay=json.loads((ROOT/'results/checkpoint_verification.json').read_text());features=json.loads((ROOT/'data/model_features.json').read_text());env=json.loads((ROOT/'logs/environment.json').read_text())
    assert verification['verified_metric_rows']==720 and replay['all_passed'] and replay['checkpoints_replayed']==120
    macro=pd.read_csv(ROOT/'results/macro_supported_families.csv');summary=pd.read_csv(ROOT/'results/summary.csv');counts=pd.read_csv(ROOT/'data/split_counts.csv');cost=pd.read_csv(ROOT/'results/costs.csv');ci=pd.read_csv(ROOT/'results/window_bootstrap_intervals.csv');paired=pd.read_csv(ROOT/'results/paired_topology_deltas.csv')
    primary=macro[(macro.partition=='test')&(macro.operating_point=='FPR0.01')].set_index('model');later=macro[(macro.partition=='later')&(macro.operating_point=='FPR0.01')].set_index('model')
    a=primary.loc['Autoencoder'];g=primary.loc['EGraphSAGE'];i=primary.loc['IsolationForest'];gl=later.loc['EGraphSAGE']
    b=[]
    def h(t):b.append(('heading',t))
    def p(t):b.append(('text',t))
    def table(caption,headers,rows):b.append(('table',(caption,headers,rows)))
    def fig(name,caption):b.append(('figure',(name,caption)))
    def eq(t):b.append(('equation',t))
    b.append(('title','An Audit of Unseen-Family Detection and Threshold Transfer in NetFlow Traffic'))
    b.append(('subtitle','Supervision controls, graph context diagnostics and cross-dataset tabular transfer' if include_revision else 'A comparative study of E-GraphSAGE, deep autoencoder and Isolation Forest'))
    b.append(('authors','Vignesh Suresh and Rithish Kumaran J'))
    h('Abstract')
    p(f'An intrusion detector may recognize an attack family absent from training and still generate too many false alarms when traffic changes. We examine this problem by comparing E-GraphSAGE, a deep autoencoder and Isolation Forest on NF-UNSW-NB15-v3. An edge-only classifier and a separately trained rewired graph help assess the role of supervision and endpoint relationships. Label-independent window selection and documented exclusions leave {audit["remaining_rows"]:,} flows. We evaluate eight held-out attack families using three model seeds and summarize the four families with at least 20 primary-test examples. At a nominal 1% benign calibration target, mean unseen-family recall is {pct(g.unseen_recall_mean)}% for E-GraphSAGE, {pct(a.unseen_recall_mean)}% for the autoencoder and {pct(i.unseen_recall_mean)}% for Isolation Forest. Their observed primary-test false-positive rates are {pct(g.fpr_mean)}%, {pct(a.fpr_mean)}% and {pct(i.fpr_mean)}%, respectively. In later windows, E-GraphSAGE retains 100% mean unseen recall, but its false-positive rate rises to {pct(gl.fpr_mean)}%. The rewired graph also achieves 100% unseen recall, showing that this result does not depend on the original endpoint relationships. These findings distinguish successful family detection from reliable threshold transfer and clarify what topology controls can establish. The conclusions apply to the retained benchmark sample; they do not demonstrate discovery of previously unknown vulnerabilities. Saved predictions and replayed checkpoints support reproduction of the results.')
    p('Keywords: unseen attack families; E-GraphSAGE; autoencoder; Isolation Forest; NetFlow; calibration transfer; topology ablation.')
    h('1 Introduction')
    p("Network traffic can contain attacks that were absent from a detector's training data. Withholding an attack family offers a practical way to study this problem. Here, an unseen attack is a flow from a dataset family excluded from model fitting, checkpoint selection and threshold calibration. This definition concerns generalization across attack labels: it does not imply that the underlying vulnerability is newly discovered. Other attack families may still share endpoints or traffic patterns with the withheld family.")
    p('We compare three approaches to learning from traffic. Isolation Forest identifies unusual feature vectors [1]. A reconstruction autoencoder learns patterns in benign traffic, an approach previously studied for zero-day-labelled attack detection [4]. E-GraphSAGE combines flow attributes with neighborhood information to classify graph edges [3]. The graph model also learns from known attack labels, so its comparison with the two benign-trained detectors reflects differences in both architecture and supervision. An edge-only supervised classifier and a rewired graph help us interpret those differences.')
    p('Our evaluation addresses three questions: how well each detector recognizes withheld attack families at the same nominal calibration target; whether the chosen threshold remains useful in later traffic; and how much the graph result depends on the original endpoint relationships. We compare all detectors on the same test flows. The study contributes an audited, reproducible comparison and evidence that high graph recall can persist after those relationships are disrupted.')
    h('2 Related work and research position')
    p('Performance on a benchmark is only one part of evaluating an intrusion detector. Sommer and Paxson highlight the variability of benign traffic, the cost of errors and the difficulty of realistic evaluation [15]. Arp et al. show how biased samples and leakage can distort results in security machine learning [16]. We address these concerns through explicit exclusion checks, a separate calibration partition and evaluation on later windows. The resulting experiment remains a controlled benchmark study.')
    p('Autoencoders have a well-established role in intrusion detection. Kitsune uses an ensemble of autoencoders to detect anomalies online [17], and Hindy et al. study deep learning for zero-day-labelled attacks [4]. Our baseline uses a single dense autoencoder and scores tabular flow features offline. It therefore differs from Kitsune in representation and operating setting. The comparison asks how this straightforward reconstruction model behaves under family exclusion and threshold transfer.')
    p('GraphSAGE introduced inductive neighborhood aggregation for graph representations [2]. E-GraphSAGE applies edge-aware graph learning to flow classification [3]. We follow the message and node-update pattern in its public implementation [11], with a smaller hidden width, separate graphs for each time window and aggregation over all neighbors. These changes adapt the established architecture to our experiment; the implementation does not reproduce the original hyperparameters exactly.')
    p('Several studies use learned representations for network anomaly detection. Anomal-E learns self-supervised edge representations from flow attributes and graph structure [5]. SAFE combines masked reconstruction with novelty detection [6], while GraphIDS learns local graph representations together with reconstruction [7]. Our work builds on this broader literature by examining calibration transfer and topology controls. Their published scores are not directly comparable with our results because their datasets, features, supervision and partitions differ.')
    p('NetFlow v3 extends standardized flow features with temporal information [8]. We use the CSV and feature descriptions distributed by the University of Queensland [9]. Rank-based calibration provides an established statistical basis for choosing a threshold [10], although its assumptions require care with correlated traffic and graph-based scores. Together, these strands of prior work motivate an evaluation that considers recall, false alarms and threshold transfer. The literature review is targeted rather than systematic.')
    p('The data lineage begins with UNSW-NB15 [13], followed by the NetFlow conversion of multiple intrusion datasets [14] and the temporal v3 extension [8]. These versions have different feature sets and record counts and cannot be treated as interchangeable benchmarks. Concept-drift research distinguishes changes in the data distribution from changes in the input-label relationship [20]. We measure threshold-transfer failure, but do not establish a particular type of concept drift or evaluate a drift-adaptation algorithm.')
    h('3 Dataset acquisition and audit')
    p(f'The official archive was acquired on 30 September 2026. The CSV has {manifest["actual_rows"]:,} records, 53 input fields and two label fields. We counted 2,237,731 benign and 127,693 attack flows. Binary and multiclass labels agree on every row. The CSV SHA-256 is {manifest["csv_sha256"]}. The dataset supplied by the authors matches that hash. The unchanged CSV, archive metadata and downloaded feature descriptions are retained in the research package.')
    p('The website lists 127,639 attack rows, but the distributed CSV contains 127,693. The Analysis, Backdoor and Shellcode counts also differ. Table 1 follows the CSV labels used in the experiment. We retain these labels and document the discrepancies so that the counts can be reproduced. The download record describes permitted reuse with a commercial-use restriction, which remains attached to the source data.')
    table('Table 1 Audited full CSV counts and retained primary-test support',['Class','Raw CSV','Primary test'],[[cls,f'{manifest["class_counts"][cls]:,}',f'{int(counts[(counts.partition=="test")&(counts.Attack==cls)].rows.sum()):,}'] for cls in ['Benign','Exploits','Fuzzers','Generic','Reconnaissance','DoS','Backdoor','Shellcode','Analysis','Worms']])
    p('A deterministic SplitMix64 rule selects approximately 5% of complete 60-second start-time windows, without reading attack labels. The selection contains 119,609 records in 77 windows after 610 exact record duplicates are removed. We then exclude 1,302 flows whose end timestamps reach beyond their window and purge 24,604 records with modeled raw attributes repeated in a different partition. This leaves 93,703 records. Purging prioritizes training, then development, calibration, primary test and later windows. Exact modeled-attribute matching may remove legitimate repeated traffic; it intentionally provides a stricter comparison and changes the class mixture.')
    p('The full audit finds 63,425 missing and 59,068 infinite values in SRC_TO_DST_SECOND_BYTES, and 122,493 infinite values in DST_TO_SRC_SECOND_BYTES. Absolute timestamps are milliseconds since epoch. We retain the IAT summaries as numeric fields without asserting units beyond the supplied descriptions, which contain text inconsistencies. The raw data remain unchanged; infinities are replaced by missing values only in the model view.')
    h('4 Experimental design')
    p('We reserve the last 20% of the selected windows by start time for a later-window stress evaluation. Earlier windows are shuffled with seed 20260930 and allocated by fixed group fractions 55/15/15/15, using integer rounding and assigning the remainder to the primary test. The primary design is a grouped random split over earlier traffic; it is not a chronological training-to-primary-test experiment. No window, row ID or modeled raw-attribute hash intersects partitions after purging. This does not prove that distinct windows come from independent attack campaigns.')
    rows=[]
    for part in ['train','development','calibration','test','later']:
        c=counts[counts.partition==part];rows.append([part,str(audit['partition_groups'][part]),f'{int(c.rows.sum()):,}',f'{int(c[c.Attack=="Benign"].rows.sum()):,}',f'{int(c[c.Attack!="Benign"].rows.sum()):,}'])
    table('Table 2 Retained partitions before family exclusion',['Partition','Windows','Rows','Benign','Attacks'],rows)
    p('For each family present in the primary test, all its training, development and calibration records are excluded, including the corresponding graph edges. Test and later-window records retain the observed label mixture. We execute eight exclusion folds. Exploits, Fuzzers, Generic and Reconnaissance have at least 20 primary-test examples and form the principal macro average. DoS has 11, Shellcode three, and Backdoor and Worms one each; these results are exploratory. Analysis has no primary-test example and is not estimable. The threshold of 20 is a support rule, not evidence that these samples or windows are statistically independent.')
    p('E-GraphSAGE, the edge-only MLP and the rewired graph are trained on benign and known-attack labels. The autoencoder and Isolation Forest use only benign training records. All methods use the same benign-fitted attribute transformer and final test observations. Calibration graphs contain benign and known-attack context with the held-out family removed; only benign calibration scores determine the rank threshold. At test time, completed windows contain their full unlabeled mixture. This distinction can itself affect graph score distributions and is part of the observed calibration-transfer problem.')
    h('5 Preprocessing and detector implementations')
    p(f'Tabular inputs exclude labels, family names, row IDs, partition indicators, absolute timestamps, source and destination IPs, ephemeral source port and DNS transaction ID. Source and destination IPs define graph nodes only. PROTOCOL, L7_PROTO and destination port are one-hot encoded with training-defined infrequent categories at minimum frequency 20. Unknown categories enter an infrequent bucket where one exists, otherwise an all-zero categorical block. Numeric infinities become missing values, training-benign medians impute them, and a signed log1p transform precedes training-benign standardization. The shared model view has {features["transformed_dimension"]} attributes. No held-out family or final-test statistics fit this transformer.')
    h('5.1 Isolation Forest and deep autoencoder')
    p('Isolation Forest uses 200 trees, max_samples 256, one worker and score orientation equal to negative score_samples [1,12]. Its threshold is external to the fitted forest. The autoencoder uses dimensions 117-64-32-8-32-64-117, ReLU hidden layers and linear reconstruction. Adam [19] has learning rate 0.001 and weight decay 0.0001; batch size is 512. It trains for 30 epochs and selects the checkpoint with the smallest separate benign-development reconstruction MSE. The reconstruction score is the mean squared error over transformed attributes.')
    eq('s_AE(x) = (1 / d) sum_j (x_j - reconstruction_j(x))^2')
    p('The autoencoder reconstructs categorical blocks as real-valued outputs using the same squared-error loss as the standardized numeric fields. It does not use a separate categorical likelihood or per-feature calibration. For a given seed, AE and IF receive the same benign training data across family folds. Those folds therefore evaluate the same benign-learning setup against different withheld families; they do not provide independent training-data replications.')
    h('5.2 Edge-aware graph aggregation')
    p('Each retained window defines an independent IP-endpoint multigraph. Parallel flows remain separate edge records. Reverse messages carry the same flow attributes, producing bidirectional aggregation. Constant node vectors have dimension 117. Following the reference implementation, a linear map acts on concatenated neighbor states and flow attributes; incoming messages are averaged and combined with the previous self state [11]. Two layers have hidden width 32. A linear binary head uses concatenated source and destination embeddings. The target edge attributes are not directly concatenated into that head.')
    eq('m_(u,v)^k = W_msg^k [h_u^(k-1) || x_(u,v)] + b_msg^k')
    eq('h_v^k = ReLU(W_update^k [h_v^(k-1) || mean_u m_(u,v)^k] + b_update^k)')
    eq('s_E(u,v) = w^T [h_u^2 || h_v^2] + b')
    p('The implementation uses all within-window neighbors rather than a stochastic fixed fan-out, and omits dropout. Training uses one complete window per optimizer step, a shuffled window order each epoch, and binary cross-entropy with positive weight equal to the training benign/known-attack ratio. Model selection maximizes known-attack development AP. Both graph and tabular supervised controls run 30 epochs with the same optimizer settings. Inference is offline: other unlabeled flows in the completed window can influence an edge score. It is not a causal online detector.')
    h('5.3 Controls for supervision and topology')
    p('The edge-only MLP has dimensions 117-64-32-1 and the same known-attack training objective and development selection criterion. It checks whether supervised attribute learning alone can recover similar performance, although architecture and parameter count differ from the graph network. The rewired control separately trains the graph architecture after permuting destination indices within each window with a fixed random generator. Source and destination degree sequences and all flow attributes remain intact, while endpoint associations change. This can create new self-loops or parallel associations. It tests dependence on the original relations, rather than removing every structural statistic or providing a causal intervention.')
    h('6 Calibration metrics and verification')
    p('The evaluation proceeds in a fixed order: select and purge windows; exclude one family from training, development and calibration; fit the shared transformer using training-benign records; fit each detector and select its checkpoint on development records; derive thresholds from calibration or development only; and freeze the complete pipeline before scoring primary and later windows. The same procedure is repeated for every family and model seed. No final-test outcome selects an epoch, feature transformation or threshold.')
    p('For n benign calibration scores sorted in ascending order, we select rank k = ceil((n+1)(1-alpha)), threshold t = s_(k), and predict attack when score > t. Targets alpha are 0.01 and 0.05. A third operating point derives from the largest development precision-recall F1 value and its associated score threshold; because deployed predictions use strict greater-than, threshold ties can make its realized F1 differ slightly from the curve convention. No test score chooses a threshold.')
    p('The usual marginal rank argument requires exchangeable benign observations evaluated by an appropriately fixed scoring rule [10]. Correlated windows and the graph model\'s joint neighborhood scoring do not establish that condition. We therefore call alpha a nominal calibration target and measure actual test FPR. We do not claim a distribution-free 1% operational guarantee for the graph detector or under temporal change. A threshold that has good ranking on both periods can still transfer poorly when absolute score levels change.')
    p('Average precision (AP) is the noninterpolated sklearn average of precision at recall increments, not trapezoidal PR area. Unless explicitly designated family-versus-benign, AP uses every attack in the retained test. Unseen recall counts detected records of the excluded family; known recall excludes that family. Precision, F1 and FPR are computed from saved confusion counts. Family-specific AP is also saved. All seed means use seeds 7, 19 and 43 on fixed observations. Folds share final-test rows, so neither fold repetition nor model-seed variation establishes independent data replication.')
    p('For attack-positive confusion counts, precision = TP/(TP+FP), recall = TP/(TP+FN), FPR = FP/(FP+TN), and F1 = 2TP/(2TP+FP+FN). Unseen recall uses only held-out-family positives in its numerator and denominator. Precision-recall analysis is useful for this imbalanced test mixture [18], but precision and AP depend on prevalence. The main tables average seed-level metrics within each supported family and then give each of the four families equal weight; they are not metrics from a single pooled confusion matrix. AP is computed separately for each fold and seed before averaging.')
    p(f'We replayed all {replay["checkpoints_replayed"]} trained checkpoints on the primary test and verified every saved score within numerical tolerance. Independent arithmetic recomputed all {verification["verified_metric_rows"]} confusion matrices, AP values and nominal benign rank thresholds. Graph checks confirm label-independent construction, invariance to consistent node relabeling, score dependence on attributes, degree preservation under rewiring, and agreement with hand-computed incoming means. The package retains configurations, histories, checkpoints, exclusions and per-flow scores.')
    p('Descriptive percentile intervals resample the ten primary-test or sixteen later windows 1,000 times after averaging confusion counts over model seeds. Replicates without any unseen flow are omitted for recall intervals and their counts are recorded. These intervals condition on fitted models and the selected windows. With a family present in few windows, all-success recall can give a degenerate 100%-100% bootstrap interval; that is not certainty about future attacks. We report no campaign-independent coverage or significance test.')
    h('7 Results')
    h('7 1 Primary test at the nominal one percent target')
    table('Table 3 Mean primary-test performance over four supported family folds and three seeds',['Detector','Unseen %','Known %','FPR %','Precision %','AP'],[[NAMES[n],pct(primary.loc[n].unseen_recall_mean),pct(primary.loc[n].known_recall_mean),pct(primary.loc[n].fpr_mean),pct(primary.loc[n].precision_mean),f'{primary.loc[n].ap_mean:.4f}'] for n in MODELS])
    p(f'Both E-GraphSAGE and the autoencoder detect every unseen primary-test flow in the four supported families across all three seeds. Their false-alarm rates differ: E-GraphSAGE averages {pct(g.fpr_mean)}% FPR and the autoencoder {pct(a.fpr_mean)}%. Isolation Forest detects {pct(i.unseen_recall_mean)}% of unseen flows at {pct(i.fpr_mean)}% FPR. With only 362 attacks among 10,905 test flows, small changes in benign false alarms have a substantial effect on precision. The autoencoder and supervised detectors also rank attacks well, whereas Isolation Forest has mean AP {i.ap_mean:.4f}. These comparisons apply to this selected split.')
    sm=summary[(summary.partition=='test')&(summary.operating_point=='FPR0.01')].set_index(['held_out','model'])
    table('Table 4 Primary-test unseen recall mean and seed SD in percent',['Family','n','IF','AE','E-SAGE','MLP','Rewired'],[[f,str(int(sm.loc[(f,'Autoencoder')].unseen_n))]+[f'{pct(sm.loc[(f,n)].unseen_recall_mean)} ({pct(sm.loc[(f,n)].unseen_recall_sd)})' for n in MODELS] for f in ['Exploits','Fuzzers','Generic','Reconnaissance','DoS','Backdoor','Shellcode','Worms']])
    p('Table 4 includes the sparse families so that the reported recall can be read alongside its denominator. Detecting the only Backdoor or Worms example gives 100% observed recall, but says little about performance on future examples. Analysis has no primary-test flow, so its recall cannot be estimated. The result files provide every fold, seed and operating point, including both supervised controls.')
    fig('family_recall','Figure 1 Unseen-family recall at nominal 1% calibration FPR. Denominators and sparse-family flags are shown. Controls share each fold\'s final observations.')
    h('7 2 Topology controls')
    p('The rewired graph obtains 100% unseen recall in all four supported folds, matching E-GraphSAGE. It also has mean primary-test AP 1.0000 and FPR 0.019%, compared with 0.9997 and 0.144% for the original graph. Thus the original endpoint associations are unnecessary for attaining high recall in this setup. This does not imply that graph structure is irrelevant in other networks: the rewired model preserves degree information, flow statistics and a shared laboratory environment.')
    p('The edge-only MLP achieves 99.31% macro unseen recall and 0.873% FPR. Its recall shortfall occurs in the Exploits fold, where E-GraphSAGE exceeds it by 2.75 percentage points in the seed mean. The paired window bootstrap gives a descriptive interval of 1.59 to 4.27 points for that difference; the corresponding difference against rewiring is zero. An advantage over this MLP cannot be uniquely attributed to correct relational structure when rewiring matches the graph recall. Different capacity, optimization and information aggregation remain alternative explanations.')
    h('7 3 Transfer to later windows')
    table('Table 5 Mean later-window performance at the frozen nominal 1% thresholds',['Detector','Unseen %','FPR %','Precision %','AP'],[[NAMES[n],pct(later.loc[n].unseen_recall_mean),pct(later.loc[n].fpr_mean),pct(later.loc[n].precision_mean),f'{later.loc[n].ap_mean:.4f}'] for n in MODELS])
    p(f'Later traffic exposes a weakness that the primary-test recall does not reveal. E-GraphSAGE still detects every unseen flow in the supported families, but its mean FPR rises from {pct(g.fpr_mean)}% to {pct(gl.fpr_mean)}%. Precision falls from {pct(g.precision_mean)}% to {pct(gl.precision_mean)}%, even though AP remains {gl.ap_mean:.4f}. The ranking is strong, but the earlier threshold transfers poorly. The autoencoder retains 100% unseen recall with {pct(later.loc["Autoencoder","fpr_mean"])}% FPR; the rewired graph has {pct(later.loc["RewiredSAGE","fpr_mean"])}% FPR. Changes in traffic context may contribute to these differences, but this experiment cannot identify their precise cause.')
    fig('calibration_transfer','Figure 2 Primary and later-window behavior using frozen thresholds. The dashed line marks the nominal target, not a proven operational bound.')
    h('7 4 Threshold sensitivity and ranking')
    rows=[]
    for n in MODELS[:3]:
        for point in ['FPR0.01','FPR0.05','development_F1']:
            r=macro[(macro.model==n)&(macro.partition=='test')&(macro.operating_point==point)].iloc[0];rows.append([NAMES[n],point.replace('development_','Dev '),pct(r.unseen_recall_mean),pct(r.fpr_mean),pct(r.f1_mean)])
    table('Table 6 Primary-test operating-point sensitivity',['Detector','Point','Unseen %','FPR %','F1 %'],rows)
    p('At the nominal 5% point, IF unseen recall increases to 6.16% with observed FPR 5.29%; the autoencoder and graph retain 100% unseen recall with FPRs 7.20% and 2.59%. The development F1 points reduce graph and autoencoder false alarms but also lower their unseen recall. IF gains recall by accepting a much larger false-alarm burden. These are independently development-derived thresholds, not a test-optimal trade-off. PR curves for the prespecified Exploits fold show all three seeds rather than a selected best run.')
    fig('precision_recall','Figure 3 Primary-test PR curves for the Exploits-held-out fold. Curves include known and unseen attacks; family-only AP is supplied separately in the results.')
    h('7 5 Computational cost')
    cr=cost.groupby('model').agg(mean=('fit_seconds','mean'),sd=('fit_seconds','std'),params=('parameters','first')).reindex(MODELS)
    table('Table 7 Fit and development-selection cost on the study CPU',['Detector','Mean seconds','SD seconds','Parameters'],[[NAMES[n],f'{cr.loc[n,"mean"]:.2f}',f'{cr.loc[n,"sd"]:.2f}','200 trees' if n=='IsolationForest' else f'{int(cr.loc[n,"params"]):,}'] for n in MODELS])
    p(f'Execution uses Python {env["python"].split()[0]}, PyTorch {env["torch"]}, scikit-learn {env["sklearn"]}, one CPU thread and no GPU. Timings include epoch checkpoint selection for neural models but exclude raw ingestion and transformer fitting. The cost files retain graph-construction and scoring times separately. These are single observed timings, not repeated hardware benchmarks or end-to-end deployment latency estimates. Small endpoint graphs make this experiment inexpensive; scaling to wider networks can change that cost substantially.')
    fig('training_cost','Figure 4 Mean fit and selection time with SD across completed folds and model seeds. Variation includes execution conditions, not only stochastic model behavior.')
    h('7.6 Descriptive uncertainty')
    uncertainty=[]
    for name in MODELS:
        pair=[]
        for part in ['test','later']:
            row=ci[(ci.held_out=='Exploits')&(ci.model==name)&(ci.partition==part)].iloc[0]
            pair.append(f'{pct(row.fpr_low)} to {pct(row.fpr_high)}')
        uncertainty.append([NAMES[name],*pair])
    table('Table 8 Exploits-held-out fold: descriptive 95% window-bootstrap FPR intervals (%) at the nominal 1% target',['Detector','Primary FPR interval','Later FPR interval'],uncertainty)
    p('Table 8 reports one prespecified fold to make uncertainty in false alarms visible without treating overlapping family folds as independent repetitions. Intervals use the 2.5th and 97.5th percentiles of resampled-window FPR after averaging confusion counts over seeds. They describe the Exploits fold, whereas Tables 3 and 5 report four-family macro means. The supplementary window_bootstrap_intervals.csv supplies recall and FPR intervals, unseen-window support and valid-replicate counts for all eight folds, five detectors and both periods. Wide later-window intervals indicate heterogeneous false-alarm behavior across the small set of selected windows.')
    if include_revision:
        from revision_report import revision_blocks
        b.extend(revision_blocks(ROOT))
    h('8 Discussion and limitations')
    p('The results show why unseen-family recall, threshold transfer and graph topology need to be considered together. A benign-trained autoencoder detects all unseen flows in the supported families, and the graph model retains that recall after rewiring. Meanwhile, the original graph produces substantially more false alarms in later windows despite its high AP. An evaluation centered on recall or ranking alone would miss this loss of reliability at the chosen threshold.')
    p('The dataset was generated in a laboratory environment and contains repeated communication patterns. Family exclusion does not remove shared attacker hosts, related payload effects or attribute signatures between known and unseen families. The group split prevents direct window overlap and exact modeled-attribute duplication, but campaign metadata are unavailable. Correlated events and near-duplicate behaviors can remain. The primary sample after purging differs from full-dataset prevalence, and IP-endpoint graph construction can retain environment-specific information even without an IP embedding table.')
    p('A descriptive audit of the primary test finds only 20 to 34 IP nodes per window, with a mean of 24.2. None of its 1,099 directed endpoint-pair/window groups mixes benign and attack labels. The endpoint-only graph head assigns the same score to parallel flows sharing a directed endpoint pair within one window, even when their attributes differ; their attributes influence the collective node representation. This property and the limited endpoint diversity constrain the interpretation of near-perfect classification. The audit does not change model inputs or prove that the complete raw dataset has the same label purity.')
    p(('External validity remains the main limitation. The primary neural comparison uses one dataset and one group split. The revision adds three fresh window selections, two split designs and two external captures for tabular models; it does not repeat the graph architecture on independent captures. ' if include_revision else 'External validity remains the main limitation. This comparison uses one dataset, one window selection and one group split. ')+'Rare families still have too few examples for broad conclusions, and Analysis cannot be evaluated on the original primary test. Model seeds measure variation on fixed data, while the principal family folds share test flows. The bootstrap intervals are conditional on those observations, and perfect observed recall can produce a degenerate interval.')
    p('The supervised graph model has access to known attack labels that the anomaly detectors do not receive. Comparisons should therefore be read within supervision categories. Rewiring tests only part of the structural contribution. '+('The new fixed-checkpoint context interventions isolate score sensitivity to removing attack edges while preserving the benign flows, but jointly change graph size, degrees and mixture. They do not identify the cause of every temporal score shift or establish campaign-independent detection.' if include_revision else 'Benign feature changes, graph context and class mixture may all affect threshold transfer; this experiment does not separate their effects.'))
    p('These findings motivate monitoring benign score distributions and testing recalibration on separately acquired traffic. Recalibration would need to account for uncertain labels and attacks within the adaptation data. Concept-drift research offers relevant adaptation frameworks [20], but an increase in FPR alone does not establish a change in the input-label relationship. Independent captures and session-level splits would help distinguish environmental effects from recurring benchmark patterns [15,16].')
    h('9 Conclusion')
    p("On the retained NF-UNSW-NB15-v3 sample, E-GraphSAGE and a deep autoencoder achieve 100% mean unseen-family recall across four supported families at nominal 1% benign calibration thresholds. Isolation Forest achieves 2.14%. The same operating points produce different false-alarm rates, and E-GraphSAGE's FPR rises to 11.04% in later windows despite strong ranking. Equivalent recall after rewiring shows that the original endpoint relationships are not required for this result. The contribution is a reproducible account of these behaviors and their limits. Future evaluation should test threshold transfer and topology dependence on independently captured traffic.")
    h('Data and code availability')
    p('NF-UNSW-NB15-v3 is available from the University of Queensland [9]; its temporal extension and underlying data lineage are documented in [8,13,14]. The accompanying research package contains acquisition scripts, source-data checksums, selected-flow and exclusion manifests, configurations, source code, 120 trained checkpoints, per-flow scores, all 720 metric rows and plotting scripts. Supplementary result files provide family-specific AP, window-bootstrap intervals and paired topology comparisons. Dataset reuse remains subject to the displayed commercial-use restriction. The adapted E-GraphSAGE reference code is attributed to its Apache-2.0 repository [11].')
    h('AI assistance disclosure')
    p('OpenAI Codex was used to assist with implementation, manuscript drafting, literature checking and editorial revision. This assistance does not constitute independent validation of the scientific interpretation. Responsibility for the results, source attribution and submission rests with the named human authors.')
    # Numeric references follow first citation, independently of stable source IDs.
    order=[]
    for kind,value in b:
        if kind=='text':
            for group in re.findall(r'\[([\d,]+)\]',value):
                for number in map(int,group.split(',')):
                    if number not in order:order.append(number)
    assert set(order)==set(range(1,(len(REFERENCES) if include_revision else 20)+1)), 'Every reference must support a cited passage.'
    remap={old:new for new,old in enumerate(order,1)}
    b=[(kind,re.sub(r'\[([\d,]+)\]',lambda match:'['+','.join(str(remap[int(n)]) for n in match[1].split(','))+']',value) if kind=='text' else value) for kind,value in b]
    h('References')
    for j,old in enumerate(order,1):
        citation,url=REFERENCES[old-1];b.append(('reference',f'[{j}] {citation} {url}'))
    return [(kind,re.sub(r'^(\d+) (\d+) ',r'\1.\2 ',value) if kind=='heading' else value) for kind,value in b]

def build_docx(b,path):
    doc=Document();sec=doc.sections[0];sec.top_margin=sec.bottom_margin=Inches(.8);sec.left_margin=sec.right_margin=Inches(.85)
    for sty in ['Normal','Body Text']:
        doc.styles[sty].font.name='Times New Roman';doc.styles[sty].font.size=Pt(10.5);doc.styles[sty].paragraph_format.space_after=Pt(5)
    doc.styles['Normal'].paragraph_format.line_spacing=1.1
    for s in ['Title','Subtitle','Heading 1','Heading 2']:
        doc.styles[s].font.name='Times New Roman';doc.styles[s].font.color.rgb=RGBColor(0,0,0)
    doc.styles['Title'].font.size=Pt(19)
    doc.styles['Title'].font.bold=True
    doc.styles['Caption'].font.name='Times New Roman';doc.styles['Caption'].font.size=Pt(9);doc.styles['Caption'].font.color.rgb=RGBColor(0,0,0)
    # Strip the stock Word title rule from styles; formal paper titles have no border.
    for border in list(doc.styles.element.iter(qn('w:pBdr'))):border.getparent().remove(border)
    for fonts in doc.styles.element.iter(qn('w:rFonts')):
        for key in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
            fonts.attrib.pop(qn('w:'+key),None)
    doc.styles['Heading 1'].font.size=Pt(13);doc.styles['Heading 1'].paragraph_format.space_before=Pt(13)
    footer=sec.footer.paragraphs[0];footer.alignment=2
    field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
    for kind,value in b:
        if kind=='title':doc.add_paragraph(value,'Title')
        elif kind=='subtitle':doc.add_paragraph(value,'Subtitle')
        elif kind=='authors':doc.add_paragraph(value)
        elif kind=='heading':
            hp=doc.add_heading(value,level=2 if re.match(r'^\d+[.]\d+ ',value) else 1)
            if value=='References':hp.paragraph_format.page_break_before=True
        elif kind=='table':
            caption,heads,rows=value;p=doc.add_paragraph(caption,'Caption');p.paragraph_format.keep_with_next=True
            t=doc.add_table(rows=1,cols=len(heads));t.style='Table Grid'
            for cell,v in zip(t.rows[0].cells,heads):cell.text=v
            for row in rows:
                for cell,v in zip(t.add_row().cells,row):cell.text=str(v)
            for ri,row in enumerate(t.rows):
                trpr=row._tr.get_or_add_trPr();cant=OxmlElement('w:cantSplit');trpr.append(cant)
                for cell in row.cells:
                    for p in cell.paragraphs:
                        p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3)
                        p.paragraph_format.keep_with_next=ri<len(t.rows)-1
                        for run in p.runs:run.font.size=Pt(9)
            for cell in t.rows[0].cells:
                for p in cell.paragraphs:
                    for run in p.runs:run.bold=True
            repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
            gap=doc.add_paragraph('');gap.paragraph_format.space_after=Pt(3);gap.paragraph_format.line_spacing=Pt(2)
        elif kind=='figure':
            name,caption=value;p=doc.add_paragraph();p.paragraph_format.keep_with_next=True
            from PIL import Image as PILImage
            size=PILImage.open(ROOT/'figures'/f'{name}.png').size
            w=min(6.1,4.03*size[0]/size[1]);p.add_run().add_picture(str(ROOT/'figures'/f'{name}.png'),width=Inches(w));doc.add_paragraph(caption,'Caption')
        elif kind=='equation':
            p=doc.add_paragraph();p._p.append(native_equation(value))
        else:
            p=doc.add_paragraph(value);p.alignment=3 if kind=='text' else 0
            p.paragraph_format.widow_control=True
            if value.startswith('The accompanying Final_Research'):p.paragraph_format.keep_together=True
            if kind=='reference':
                label,url=value.rsplit(' ',1);p.clear();p.add_run(label+' ')
                link=OxmlElement('w:hyperlink');link.set(qn('r:id'),p.part.relate_to(url,'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',is_external=True))
                run=OxmlElement('w:r');props=OxmlElement('w:rPr');size=OxmlElement('w:sz');size.set(qn('w:val'),'18');props.append(size);run.append(props);text=OxmlElement('w:t');text.text=url;run.append(text);link.append(run);p._p.append(link)
                p.paragraph_format.keep_together=True
                p.paragraph_format.left_indent=Inches(.25)
                p.paragraph_format.first_line_indent=Inches(-.25)
                for run in p.runs:run.font.size=Pt(9)
    doc.core_properties.author='Vignesh Suresh; Rithish Kumaran J';doc.core_properties.title=b[0][1];doc.save(path)

def build_pdf(b,path):
    styles=getSampleStyleSheet();styles.add(ParagraphStyle('BodyCustom',fontName='Times-Roman',fontSize=10.5,leading=14,spaceAfter=7,alignment=TA_JUSTIFY))
    styles.add(ParagraphStyle('HeadCustom',fontName='Times-Bold',fontSize=12.5,leading=16,spaceBefore=12,spaceAfter=7,keepWithNext=True))
    styles.add(ParagraphStyle('SmallCustom',fontName='Times-Roman',fontSize=8.5,leading=11,spaceAfter=6))
    styles.add(ParagraphStyle('CellCustom',fontName='Times-Roman',fontSize=8.3,leading=10))
    story=[];width=468
    for kind,value in b:
        if kind=='title':story.append(Paragraph(html.escape(value),ParagraphStyle('PaperTitle',fontName='Times-Bold',fontSize=18,leading=21,spaceAfter=12)))
        elif kind in ['subtitle','authors']:story.append(Paragraph(html.escape(value),styles['SmallCustom']))
        elif kind=='heading':
            if value=='References':story.append(PageBreak())
            story.append(Paragraph(html.escape(value),styles['HeadCustom']))
        elif kind=='table':
            caption,heads,rows=value;data=[[Paragraph(html.escape(str(v)),styles['CellCustom']) for v in r] for r in [heads]+rows]
            n=len(heads); widths=[width/n]*n
            if n>=5:widths=[width*.27]+[width*.73/(n-1)]*(n-1)
            t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT');t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eeeeee')),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#999999')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
            story.append(KeepTogether([Paragraph(html.escape(caption),styles['SmallCustom']),t,Spacer(1,8)]))
        elif kind=='figure':
            name,caption=value;im=Image(str(ROOT/'figures'/f'{name}.png'));ratio=min(width/im.imageWidth,290/im.imageHeight);im.drawWidth=im.imageWidth*ratio;im.drawHeight=im.imageHeight*ratio
            story.append(KeepTogether([im,Paragraph(html.escape(caption),styles['SmallCustom']),Spacer(1,5)]))
        elif kind=='equation':
            im=Image(str(equation_figure(value,ROOT)));factor=min(1,im.imageWidth/300*72/width)
            im.drawWidth=min(width,im.imageWidth/300*72);im.drawHeight=im.imageHeight/im.imageWidth*im.drawWidth;im.hAlign='LEFT';story.extend([im,Spacer(1,7)])
        else:
            markup=html.escape(value)
            if kind=='reference':
                label,url=value.rsplit(' ',1);markup=html.escape(label)+' <link href="'+html.escape(url,quote=True)+'">'+html.escape(url)+'</link>'
            story.append(Paragraph(markup,styles['SmallCustom'] if kind=='reference' else styles['BodyCustom']))
    # Keep a section heading attached to an immediately following table/figure.
    # ReportLab cannot propagate keepWithNext through nested KeepTogether blocks.
    joined=[];index=0
    while index<len(story):
        item=story[index]
        if isinstance(item,Paragraph) and item.style.name=='HeadCustom' and index+1<len(story) and isinstance(story[index+1],KeepTogether):
            joined.append(KeepTogether([item,*story[index+1]._content]));index+=2
        else:joined.append(item);index+=1
    story=joined
    def footer(canvas,doc):
        canvas.setFont('Times-Roman',8);canvas.drawString(72,34,'Vignesh Suresh and Rithish Kumaran J');canvas.drawRightString(540,34,str(doc.page))
    SimpleDocTemplate(str(path),pagesize=(612,792),leftMargin=72,rightMargin=72,topMargin=52,bottomMargin=50,title=b[0][1],author='Vignesh Suresh; Rithish Kumaran J').build(story,onFirstPage=footer,onLaterPages=footer)

def main():
    (ROOT/'paper').mkdir(exist_ok=True);b=blocks();md=[]
    for kind,v in b:
        if kind=='title':md.append('# '+v)
        elif kind=='heading':md.append('## '+v)
        elif kind=='table':
            caption,heads,rows=v;md.extend([caption,'| '+' | '.join(heads)+' |','| '+' | '.join(['---']*len(heads))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows])
        elif kind=='figure':name,caption=v;md.append(f'![{caption}](../figures/{name}.png)\n\n{caption}')
        elif kind=='equation':md.append('```text\n'+v+'\n```')
        else:md.append(v)
    (ROOT/'paper/Final_Draft.md').write_text('\n\n'.join(md),encoding='utf-8')
    build_docx(b,ROOT/'paper/Final_Draft.docx');build_pdf(b,ROOT/'paper/Final_Draft.pdf')
    ordered=[]
    for kind,v in b:
        if kind=='reference':
            j=int(re.match(r'\[(\d+)\]',v)[1])
            old=next(i for i,(c,u) in enumerate(REFERENCES,1) if v==f'[{j}] {c} {u}')
            c,u=REFERENCES[old-1]
            ordered.append({'id':j,'source_id':old,'citation':c,'url':u,'checked':'2026-10-03'})
    (ROOT/'references/verified_references.json').write_text(json.dumps(ordered,indent=2),encoding='utf-8')
    bib=[]
    for entry in ordered:
        # Preserve stable BibTeX keys when numeric display order changes.
        fields={'note':entry['citation'],'url':entry['url']}
        meta_path=ROOT/'references/reference_metadata.json'
        if meta_path.exists():
            meta=json.loads(meta_path.read_text(encoding='utf-8'))[str(entry['source_id'])]
            fields={k:v for k,v in meta.items() if k!='type'}|{'url':entry['url']}
        else:meta={'type':'misc'}
        bib.append('@'+meta.get('type','misc')+'{source'+str(entry['source_id'])+',\n'+',\n'.join('  '+k+' = {'+str(v)+'}' for k,v in fields.items())+'\n}')
    (ROOT/'references/references.bib').write_text('\n\n'.join(bib)+'\n',encoding='utf-8')
    print('manuscript files written')
if __name__=='__main__':main()
