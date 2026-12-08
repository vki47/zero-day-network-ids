"""Refit selected single-feature trees and verify hand-evaluated leaf scores."""
from pathlib import Path
from runtime_setup import configure_runtime
configure_runtime()
import json
import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import average_precision_score
from verify_revision import cutoff,check
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/revision_20261208'

def main():
    data=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz')
    rows=pd.read_csv(OUT/'shortcut_stumps.csv',float_precision='round_trip')
    scores=pd.read_csv(OUT/'shortcut_scores.csv.gz',float_precision='round_trip')
    candidates=pd.read_csv(OUT/'shortcut_candidates.csv',float_precision='round_trip')
    checked=0
    for family,r in rows.groupby('held_out',sort=False):
        config=r.iloc[0];column=config.feature
        best=candidates[candidates.held_out==family].sort_values('development_ap',ascending=False,kind='stable').iloc[0]
        assert best.feature==column and np.isclose(best.development_ap,config.development_ap)
        parts={s:data[data.partition==s].reset_index(drop=True) for s in ['train','development','calibration','test','later']}
        median=float(parts['train'].loc[parts['train'].Label==0,column].median())
        x={s:a[[column]].replace([np.inf,-np.inf],np.nan).fillna(median).to_numpy(dtype=np.float64) for s,a in parts.items()}
        keep=parts['train'].Attack!=family;dev=parts['development'].Attack!=family
        model=DecisionTreeClassifier(max_depth=1,class_weight='balanced',random_state=7).fit(x['train'][keep],parts['train'].loc[keep,'Label'])
        assert model.tree_.node_count==3
        split=model.tree_.threshold[0];assert split==config.tree_split
        values=model.tree_.value[:,0,:]
        # This recorded sklearn version stores normalized class proportions.
        # Re-normalizing them would introduce an extra floating-point operation.
        assert np.allclose(values.sum(1),1.,atol=1e-12)
        probabilities=values[:,1]
        def hand_score(a):return np.where(a[:,0].astype(np.float32)<=split,probabilities[1],probabilities[2])
        t=cutoff(hand_score(x['calibration'][parts['calibration'].Label==0]))
        assert np.isclose(average_precision_score(parts['development'].loc[dev,'Label'],hand_score(x['development'][dev])),config.development_ap)
        for _,row in r.iterrows():
            q=scores[(scores.held_out==family)&(scores.partition==row.partition)]
            assert np.array_equal(q.row_id,parts[row.partition].row_id)
            assert np.array_equal(q.score.to_numpy(),hand_score(x[row.partition]))
            assert t==row.threshold
            check(q,t,row,family);checked+=1
    (OUT/'shortcut_verification.json').write_text(json.dumps(dict(all_passed=True,selected_tree_refits=4,metric_rows_checked=checked,hand_evaluated_leaf_probabilities=True,selection_uses='known-attack development AP; recorded candidate grid; no final-test selection'),indent=2))
    print('shortcut checks passed:',checked,'metric rows; four refits and hand-evaluated leaf scores')

if __name__=='__main__':main()
