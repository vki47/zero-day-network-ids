"""Typeset the aggregate tables and compare disjoint samples."""
from combined_fetch import ROOT,RECORDS
import pandas as pd, numpy as np, json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
out=ROOT/'results/combined'
dest=ROOT/'paper/Combined'
assert json.loads((out/'checks.json').read_text())['passed']
names={'EGraphSAGE':'E-GraphSAGE','Autoencoder':'Autoencoder','IsolationForest':'Isolation Forest'}
caps=dict(zip(RECORDS,['BoT-IoT','ToN-IoT','CIC-2018']))
def write(name,rows):
    (dest/name).write_text(''.join(' & '.join(r)+r' \\'+'\n' for r in rows))
ttl=pd.read_csv(out/'ttl_means.csv').set_index(['model','features','partition'])
write('ttl_rows.tex',[[name,desc]+[f'{100*ttl.loc[(m,f,p),k]:.2f}' for p in ('test','later') for k in ('unseen_recall','fpr')] for m,name in names.items() for f,desc in [('Full','Included'),('Reduced','Removed')]])
a=pd.read_csv(out/'external_means.csv',dtype={'block':str})
pool=a[a.block=='pooled'].set_index(['dataset','model'])
rows=[];support=[]
for cap,short in caps.items():
    s=pd.read_csv(out/f'{cap}_support.csv').sum(numeric_only=True)
    z=pool.loc[(cap,'EGraphSAGE')]
    assert s.overlap==0 and s.retained==z.attacks+z.benign
    support.append([short]+[f'{int(x):,}' for x in [s.selected,s.crossing,s.duplicates,s.retained,z.windows,z.attacks_minutes,z.benign_minutes]])
    for m,label in names.items():
        q=pool.loc[(cap,m)]
        r=[short,label]
        for k in ['recall','fpr']:
            r.extend([f'{100*q[k]:.2f} [{100*q[k+"_lo"]:.2f}--{100*q[k+"_hi"]:.2f}]',f'{100*q[k+"_min"]:.2f}--{100*q[k+"_max"]:.2f}'])
        rows.append(r)
write('support_rows.tex',support)
write('transfer_rows.tex',rows)
plt.rcParams.update({'font.size':10,'pdf.fonttype':42})
fig,axes=plt.subplots(1,2,figsize=(9.6,4.35),sharey=True)
for ax,k,title in zip(axes,['recall','fpr'],['Attack flows detected (%)','Benign flows flagged (%)']):
    for i,(cap,short) in enumerate(caps.items()):
        if i%2==0: ax.axhspan(i*3-.5,i*3+2.5,color='#edf3f7',zorder=0)
        for j,(m,label) in enumerate(names.items()):
            y=i*3+j
            v=a[(a.dataset==cap)&(a.model==m)&(a.block!='pooled')][k].values*100
            ax.plot([min(v),max(v)],[y,y],color='#6b8caa',lw=1.4)
            ax.scatter(v,[y-.16,y,y+.16],color='#276796',s=18,clip_on=False,zorder=3)
            ax.scatter(100*pool.loc[(cap,m),k],y,marker='D',color='#b53d15',s=34,edgecolor='white',linewidth=.55,zorder=4)
    ax.set_xlim(-3,103);ax.set_ylim(8.5,-.5);ax.set_xticks([0,25,50,75,100])
    ax.set_title(title,weight='bold',pad=10)
    ax.grid(axis='x',color='#cdd4dc',lw=.6)
    ax.spines[:].set_visible(False);ax.tick_params(length=0,pad=5)
axes[0].set_yticks(range(9),[f'{c}   /   {m}' for c in caps.values() for m in names.values()])
fig.legend(handles=[Line2D([],[],marker='o',ls='',color='#276796',label='Individual sample'),Line2D([],[],marker='D',ls='',color='#b53d15',label='Pooled')],loc='lower center',ncol=2,frameon=False)
fig.tight_layout(rect=[0,.07,1,1])
fig.savefig(dest/'external.pdf',bbox_inches='tight',metadata={'CreationDate':None})

rank=pd.read_csv(out/'ranking.csv')
assert len(rank)==27 and not rank.duplicated(['dataset','model','seed']).any()
aucs=rank.groupby(['model','dataset']).auc.mean()
write('ranking_rows.tex',[[name]+[f'{aucs.loc[(m,d)]:.3f}' for d in caps] for m,name in names.items()])
