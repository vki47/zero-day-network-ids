"""Manuscript additions generated from executed revision measurements."""
import pandas as pd
import numpy as np
import json

def pct(x):return f'{100*float(x):.2f}'

def revision_blocks(root):
    out=root/'results/revision_20261208'
    required=['verification.json','baseline_metrics.csv','feature_ablations.csv','graph_context_interventions.csv','rolling_calibration.csv','split_sensitivity.csv','external_metrics.csv','external_provenance.json','independent_verification.json']
    for name in required:
        if not (out/name).is_file():raise FileNotFoundError(f'Revision measurement or verification missing: {name}')
    verification=json.loads((out/'independent_verification.json').read_text())
    assert verification['all_passed']
    assert json.loads((out/'shortcut_verification.json').read_text())['all_passed']
    b=[]
    def h(t):b.append(('heading',t))
    def p(t):b.append(('text',t))
    def table(cap,heads,rows):b.append(('table',(cap,heads,rows)))
    h('7.7 Post-review protocol and stronger baselines')
    p('The following experiments were specified after inspection of the original results and are exploratory. They preserve the original data, checkpoints and reported metrics. We added supervised random forests, benign-only nearest-neighbor novelty detection, an Isolation Forest sample-size sensitivity analysis, retrained feature-group ablations, fixed-checkpoint graph-context interventions, chronological split sensitivity and cross-dataset tabular transfer. These additions investigate the benchmark behavior; they are not evidence for a new detector architecture.')
    p('Random forests [21] use 200 trees and balanced bootstrap class weights. Leaf sizes 1, 10 and 50 are selected separately in each family fold and seed by known-attack development AP. Isolation Forest uses 200 trees with max_samples in 256, 2048 and 8192; selection minimizes the absolute deviation of benign development FPR from 1% using a training-benign rank threshold. This benign-only criterion never uses attack labels. kNN uses Euclidean distance to the closest transformed benign training row, with k fixed at 1, following distance-to-neighbor outlier scoring [22]. All final operating points use the separate benign calibration partition and strict score > threshold. We report three seeds, but kNN is deterministic and its repeated values provide no additional replication. These additions do not constitute an exhaustive search for each method.')
    reuse=json.loads((out/'verification.json').read_text())['benign_fold_reuse']
    assert all(r['identical_test_scores'] for r in reuse)
    p('Replay confirms that, within each seed, the original autoencoder and Isolation Forest have identical primary-test scores in all eight family folds. They represent three benign fits per detector with eight family-specific recall denominators, not eight independently held-out training experiments. We retain the historical 120 checkpoint files for traceability; their count must not be interpreted as 120 independent data replications. The revised benign baselines are explicitly fitted once per seed and reused across family evaluations.')
    m=pd.read_csv(out/'baseline_metrics.csv');supported=['Exploits','Fuzzers','Generic','Reconnaissance']
    macro=m[m.held_out.isin(supported)].groupby(['model','partition'])[['unseen_recall','fpr','ap']].mean()
    labels={'RandomForest':'Random forest','IF_benign_selected':'Selected IF','IsolationForest':'Isolation Forest','kNN':'kNN'}
    table('Table 9 Added baselines: four-family macro means at nominal 1% benign calibration',['Detector','Primary unseen %','Primary FPR %','Later unseen %','Later FPR %'],[[labels[n],pct(macro.loc[(n,'test'),'unseen_recall']),pct(macro.loc[(n,'test'),'fpr']),pct(macro.loc[(n,'later'),'unseen_recall']),pct(macro.loc[(n,'later'),'fpr'])] for n in ['RandomForest','IF_benign_selected','kNN']])
    p('The random forest provides a supervised tabular comparator for the graph and MLP. The Isolation Forest sweep checks whether increasing the subsample size changes the original weak operating point, while preserving benign-only model selection. Equal nominal calibration targets do not imply equal realized FPR. A poor observed result remains a result for the specified representation, search grid and selection criterion, rather than proof that the detector family is unsuitable.')
    h('7.8 Feature shortcuts and split sensitivity')
    p('For four supported family folds, we retrain a 100-tree random forest with leaf size 10 and seed 7 on all features, each feature group alone, and each group removed. Service features are protocol, application protocol and destination port. Temporal features are columns containing IAT, DURATION, SECOND or MILLISECONDS; other retained numeric attributes form the remaining group. Each variant fits its own benign-only transformer and calibration threshold. These are grouped retraining ablations of the tabular comparator, not feature importance claims for the graph or autoencoder.')
    a=pd.read_csv(out/'feature_ablations.csv');a=a[a.partition=='test'].groupby('variant')[['unseen_recall','fpr']].mean()
    viewlabels={'all':'All','only_other':'Other only','only_service':'Service only','only_temporal':'Temporal only','without_other':'Without other','without_service':'Without service','without_temporal':'Without temporal'}
    table('Table 10 Retrained feature-group ablations: primary four-family macro means',['Feature view','Unseen %','FPR %'],[[viewlabels[n],pct(r.unseen_recall),pct(r.fpr)] for n,r in a.iterrows()])
    st=pd.read_csv(out/'shortcut_stumps.csv');st_primary=st[st.partition=='test'];st_later=st[st.partition=='later']
    assert set(st.feature)=={'MIN_TTL'} and set(st.tree_split)=={61.0}
    p(f'A sharper shortcut probe fits a balanced decision stump separately on each retained raw numeric column, using seed 7, a benign-training median for missing values, and a single split. The feature is selected only by known-attack development AP within each supported family fold; ties retain the fixed source-column order. All four folds select MIN_TTL with a split at 61. At a separately calibrated nominal 1% point, the stump achieves {pct(st_primary.unseen_recall.mean())}% primary unseen recall and {pct(st_primary.fpr.mean())}% primary FPR. Later macro recall is {pct(st_later.unseen_recall.mean())}% with {pct(st_later.fpr.mean())}% FPR. Thus one TTL attribute can reproduce the saturated primary detection result without graph structure or deep representation learning. TTL is affected by endpoints and routing; this diagnostic supports a laboratory-signature interpretation but does not establish a causal mechanism or generalize the rule to other networks. Selected stumps are independently refitted and their leaf scores hand-evaluated during verification.')
    s=pd.read_csv(out/'split_sensitivity.csv');aud=json.loads((out/'split_audit.json').read_text())
    p('Three new label-independent 5% complete-window selections use seeds 20261208, 20261209 and 20261210. Each receives a chronological 55/15/15/15 split and a separately shuffled grouped-random split. We repeat the crossing-flow exclusion and cross-partition exact-feature purge for every design. A fixed 100-tree, leaf-size-10 random forest with seed 7 is fitted in four family-exclusion folds; calibration remains separate. Neither primary nor later test performance selects this configuration. These sensitivity runs do not repeat all neural architectures, and selections may overlap.')
    by=s.groupby(['design','selection_seed'])[['unseen_recall','fpr']].mean()
    table('Table 11 Fresh-window split sensitivity: random-forest four-family macro means',['Design','Selection seed','Unseen %','FPR %'],[['Chronological' if design=='chronological' else 'Grouped random',str(seed),pct(r.unseen_recall),pct(r.fpr)] for (design,seed),r in by.iterrows()])
    fresh=sum(x['strict_new_host_test_rows'] for x in aud['splits'])
    p(f'Across the six designs, {fresh} test flows have both endpoints absent from their training hosts. This strict host-novelty diagnostic shows why window separation alone cannot establish host-disjoint generalization. Endpoint addresses are not authenticated attacker or campaign identities. The package has no campaign annotation that would justify claiming a campaign-disjoint evaluation; that requirement remains unresolved. The full raw CSV was independently recounted and its SHA-256 rechecked during these runs.')
    h('7.9 Graph-context interventions and oracle recalibration')
    c=pd.read_csv(out/'graph_context_interventions.csv')
    p('For each of four supported folds and three saved graph seeds, we freeze the checkpoint and its original benign calibration threshold. We score calibration and later windows with observed context, all attack edges removed, and attack context thinned toward the calibration attack prevalence. Every benign row is retained and paired by row ID across interventions. Thinning uses five fixed random seeds and caps the attack count at the available count in each window; it cannot increase a sparse window to the target prevalence. Context removal uses ground-truth labels and jointly changes graph degree and size. It is an oracle diagnostic of score sensitivity, not a deployable preprocessing method or complete causal explanation of temporal shift.')
    cm=c.groupby(['context','partition']).fpr.mean()
    contextlabels={'observed':'Observed','matched_prevalence':'Prevalence matched','benign_only':'Benign only'}
    table('Table 12 Fixed-checkpoint benign FPR (%) under graph-context interventions',['Context','Calibration','Later'],[[contextlabels[n],pct(cm.loc[(n,'calibration')]),pct(cm.loc[(n,'later')])] for n in ['observed','matched_prevalence','benign_only']])
    p(f'With every attack edge removed, later-window FPR is {pct(cm.loc[("benign_only","later")])}%, compared with {pct(cm.loc[("observed","later")])}% under observed context. This paired comparison quantifies a context effect for these checkpoints and windows. Any residual false alarms cannot be explained by the mere presence of attack edges. Matching the global target does not guarantee matching endpoint-conditional mixtures or topology.')
    r=pd.read_csv(out/'rolling_calibration.csv')
    totals=r.groupby(['mode','held_out','seed'])[['fp','benign','tp','attacks','unseen_n']].sum()
    # Unseen true positives are recovered independently from original scores by the verifier.
    ru=pd.read_csv(out/'rolling_unseen_counts.csv').groupby(['mode','held_out','seed'])[['unseen_tp','unseen_n']].sum()
    roll=[]
    for mode in ['fixed','oracle_rolling']:
        z=totals.loc[mode];u=ru.loc[mode]
        roll.append(['Fixed' if mode=='fixed' else 'Oracle rolling',pct((z.fp/z.benign).mean()),pct((u.unseen_tp/u.unseen_n).mean())])
    table('Table 13 Later-window graph calibration: four-family, three-seed means',['Threshold rule','FPR %','Unseen recall %'],roll)
    p(f'The tested rolling rule does not improve the observed false-alarm burden: FPR changes from {roll[0][1]}% under the fixed threshold to {roll[1][1]}% under oracle rolling calibration. Its unseen recall is {roll[1][2]}%. This is a negative result for this four-batch rule, not evidence that adaptation in general fails. Similarly, the small FPR change after removing attack context rejects a simple attack-presence explanation without isolating benign feature shift from changes in benign graph structure.')
    p('Oracle rolling recalibration begins with the original benign calibration pool. Before scoring each later window, it computes the 1% rank threshold from the preceding four available benign score batches; the initial calibration batch counts as one batch until four later batches exist. Only after a window is scored are its verified benign scores appended. No current or future label chooses that window\'s threshold. This establishes time ordering but assumes immediate, error-free benign labels and reuses jointly computed offline graph scores. It does not establish a distribution-free guarantee, label-free adaptation or robustness to poisoned feedback.')
    h('7.10 Cross-dataset tabular transfer')
    prov=json.loads((out/'external_provenance.json').read_text());e=pd.read_csv(out/'external_metrics.csv')
    common=', '.join(prov['common_features'])
    p(f'We acquired official NF-ToN-IoT and NF-CSE-CIC-IDS2018 NetFlow V1 archives from the University of Queensland [9,14]. Their older schema lacks the V3 temporal fields. We therefore refit tabular random forests and Isolation Forests using only the shared attributes: {common}. Source fitting and source thresholds use the original UNSW V3 training and benign calibration partitions. The random forest uses 200 trees, leaf size 10 and balanced weights; Isolation Forest uses 200 trees and max_samples 2048. Three source seeds are scored on both targets without target-based configuration selection. No equivalence of family names across datasets is assumed.')
    p('Each target is sampled by a fixed 5% row-ID hash independent of labels. Exact modeled-feature duplicates and overlaps with the source benchmark are removed before assigning row IDs divisible by five to a target calibration subset and all others to the target test. This assignment is not chronological. Source-threshold transfer and an explicitly oracle target-benign recalibration are reported separately; target test rows fit neither transformer nor threshold. These are binary cross-capture tests, not additional graph-family folds.')
    entries=[]
    for q in prov['datasets']:
        entries.append([q['dataset'],f'{q["full_rows"]:,}',f'{q["retained_target_test_rows"]:,}',f'{q["target_test_attacks"]:,}'])
    table('Table 14 External target support after sampling and exact-feature exclusions',['Target V1 dataset','Full rows','Test rows','Test attacks'],entries)
    em=e.groupby(['target','model','calibration'])[['recall','fpr','ap']].mean()
    table('Table 15 Cross-dataset tabular transfer: three-source-seed means',['Target','Detector','Calibration','Recall %','FPR %','AP'],[[target,labels[n],mode.replace('oracle_target_recalibration','Oracle target').replace('source_threshold','Source'),pct(r.recall),pct(r.fpr),f'{r.ap:.4f}'] for (target,n,mode),r in em.iterrows()])
    p('The random forest\'s target AP is below the retained target attack prevalence in both captures. The external failure therefore includes loss of useful ranking, not merely a score offset that an oracle target threshold can remove. AP is calculated on the deduplicated target test mixture; its prevalence differs from the raw capture counts.')
    p('The external tests measure transfer to different captures with a reduced feature space. They cannot establish graph transfer, temporal-feature robustness or independence from every laboratory shortcut. Target sampling, feature deduplication and the source training sample affect the estimand. Exact exclusions and per-flow scores are retained so that the rates can be audited. Public code hosting, additional modern graph baselines and independent campaign annotations remain future work.')
    return b
