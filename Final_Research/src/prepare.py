import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from runtime_setup import configure_runtime
configure_runtime()
import pandas as pd
import numpy as np
import json, hashlib

def main():
    config=json.loads((ROOT/'configs/benchmark.json').read_text())
    d=pd.read_csv(ROOT/'data/selected_flows.csv.gz')
    crossing=d.FLOW_END_MILLISECONDS >= (d.window+1)*60000
    excluded=d.loc[crossing,['row_id','window','Attack']].copy(); excluded['reason']='flow crosses end of one-minute window'
    d=d[~crossing].copy()
    windows=np.sort(d.window.unique()); later_n=int(np.ceil(len(windows)*config['later_window_fraction']))
    later=windows[-later_n:]; main_windows=windows[:-later_n]
    rng=np.random.default_rng(config['split_seed']); main_windows=rng.permutation(main_windows)
    n=len(main_windows); a=int(n*.55);b=a+int(n*.15);c=b+int(n*.15)
    mapping={int(w):s for ws,s in [(main_windows[:a],'train'),(main_windows[a:b],'development'),(main_windows[b:c],'calibration'),(main_windows[c:],'test'),(later,'later')] for w in ws}
    d['partition']=d.window.map(mapping)
    # Remove identical modeled raw attributes across partitions with fixed priority.
    # This purges obvious feature duplicates, not all shared attack campaigns.
    drop=['Label','Attack','row_id','window','partition','FLOW_START_MILLISECONDS','FLOW_END_MILLISECONDS','IPV4_SRC_ADDR','IPV4_DST_ADDR','DNS_QUERY_ID','L4_SRC_PORT']
    features=[col for col in d if col not in drop]
    d['feature_hash']=pd.util.hash_pandas_object(d[features],index=False).astype('uint64')
    order={'train':0,'development':1,'calibration':2,'test':3,'later':4}
    owner=d.assign(priority=d.partition.map(order)).groupby('feature_hash').priority.min()
    repeated=d.partition.map(order)>d.feature_hash.map(owner)
    removed=d.loc[repeated,['row_id','window','Attack']].copy();removed['reason']='identical modeled raw attributes in earlier-priority partition'
    excluded=pd.concat([excluded,removed],ignore_index=True)
    d=d[~repeated].copy().reset_index(drop=True)
    d.to_csv(ROOT/'data/benchmark_flows.csv.gz',index=False)
    d[['row_id','window','partition','Attack','Label','feature_hash']].to_csv(ROOT/'data/split_manifest.csv.gz',index=False)
    excluded.to_csv(ROOT/'data/excluded_rows.csv.gz',index=False)
    d.groupby(['partition','Attack']).size().rename('rows').reset_index().to_csv(ROOT/'data/split_counts.csv',index=False)
    d.groupby(['partition','window']).size().rename('rows').reset_index().to_csv(ROOT/'data/partition_windows.csv',index=False)
    window_sets={s:set(d.loc[d.partition==s,'window']) for s in order}
    hash_sets={s:set(d.loc[d.partition==s,'feature_hash']) for s in order}
    assert all(not window_sets[s]&window_sets[t] and not hash_sets[s]&hash_sets[t] for s in order for t in order if s!=t)
    audit={'cross_window_flows_removed':int(crossing.sum()),'identical_feature_rows_purged_across_partitions':int(repeated.sum()),'remaining_rows':len(d),'window_intersections':0,'modeled_attribute_hash_intersections':0,'row_id_unique':bool(d.row_id.is_unique),'features':features,'feature_exclusions':drop,'partition_groups':{s:len(window_sets[s]) for s in order},'split_seed':config['split_seed'],'primary_design':'random disjoint start-time windows in earlier 80%; chronologically later 20% reserved as stress test','limitations':['Time windows are not independently labelled attack campaigns. Near duplicate campaigns can remain across windows.','Graph inference uses full completed windows, including other unlabeled test flows.','Primary split is grouped random, not chronological deployment evaluation.','Only one group selection and split seed is used.']}
    (ROOT/'data/leakage_audit.json').write_text(json.dumps(audit,indent=2))
    print(json.dumps(audit,indent=2));print(d.groupby(['partition','Attack']).size().to_string())

if __name__=='__main__': main()
