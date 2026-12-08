"""Describe endpoint diversity without changing the frozen models or thresholds."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from runtime_setup import configure_runtime
configure_runtime()
import pandas as pd,json

def main():
    data=pd.read_csv(ROOT/'data/benchmark_flows.csv.gz');result={}
    for partition,d in data.groupby('partition'):
        n=d.groupby('window').apply(lambda g:len(set(g.IPV4_SRC_ADDR)|set(g.IPV4_DST_ADDR)))
        pairs=d.groupby(['window','IPV4_SRC_ADDR','IPV4_DST_ADDR']).Label.agg(['size','nunique'])
        result[partition]={'windows':len(n),'nodes_per_window_min':int(n.min()),'nodes_per_window_mean':float(n.mean()),'nodes_per_window_max':int(n.max()),'directed_window_endpoint_pairs':len(pairs),'pairs_with_mixed_binary_labels':int((pairs['nunique']>1).sum()),'flows_in_mixed_pairs':int(pairs.loc[pairs['nunique']>1,'size'].sum())}
    result['interpretation']='Descriptive label audit after evaluation; labels do not construct model graphs. Endpoint-only heads assign equal scores to parallel flows sharing a directed endpoint pair in one window.'
    (ROOT/'results/graph_context_audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
