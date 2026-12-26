from extend_figures import ROOT,CAPS,LABELS,write,pair,pct,pd
q=pd.read_csv(ROOT/'results/transfer/summary.csv').set_index(['dataset','method','policy','model'])
rows=[]
for c,name in list(CAPS.items())+[('unsw','UNSW')]:
    for m,label in LABELS.items():
        def get(k,p):return q.loc[c,k,p,m]
        k='reverse' if c=='unsw' else 'fixed'
        a=get(k,'source');b=get(k,'recal')
        rows.append([name,label,f'{a.auc:.3f}',pct(a.recall_at_one),pair(a),pair(b),pct(b.precision),'--' if c=='unsw' else pair(get('target_fit','local'))])
write(ROOT/'paper/Extended','decisions',rows)
write(ROOT/'paper/Extended','removed',[[name,label]+[pair(q.loc[c,'reduced',p,m]) for p in ['source','recal']] for c,name in CAPS.items() for m,label in LABELS.items()])
