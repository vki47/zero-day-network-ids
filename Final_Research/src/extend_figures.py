"""Generate the time-study table bodies and paired plots from compact evidence."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from extend_time import *
DEST=ROOT/'paper/Time'
DEST.mkdir(parents=True,exist_ok=True)
CAPS=dict(zip(TARGETS,['BoT-IoT','ToN-IoT','CIC-2018']))
LABELS=dict(zip(MODELS,['E-GraphSAGE','Autoencoder','Isolation Forest']))
def write(dest,name,rows):
    (dest/(name+'.tex')).write_text(''.join(' & '.join(map(str,row))+r' \\'+'\n' for row in rows))
def pct(n):return f'{100*n:.2f}' if np.isfinite(n) else '--'
def pair(r):return pct(r.recall)+' / '+pct(r.fpr)
def main():
    s=read('source_summary.csv')
    a=s.groupby(['design','scope','model'])[['recall','fpr','minute_recall','minute_fpr']].mean()
    rows=[]
    for key,nm in [('unsw1','One minute'),('unsw5','Five minutes'),('host','Source groups')]:
        for m in MODELS:
            r=a.loc[(key,'all',m)]
            rows.append([nm,LABELS[m],pair(r),pct(r.minute_recall)+' / '+pct(r.minute_fpr),pair(a.loc[(key,'common',m)])])
    write(DEST,'temporal',rows)
    q=read('weighting.csv').query('width==1').set_index(['sample','dataset','model','metric'])
    rows=[]
    for c,label in CAPS.items():
        for m in MODELS:
            for metric in ['recall','fpr']:
                row=[label,LABELS[m],metric.upper() if metric=='fpr' else 'Recall']
                for sample in ['original','fresh']:
                    r=q.loc[(sample,c,m,metric)]
                    row+=[pct(r.flow),pct(r.minute),pct(r.top5)]
                rows.append(row)
    write(DEST,'weights',rows)
    rows=[]
    for c,name in CAPS.items():
        p=read(c+'_pair.csv').groupby(['width','scope','model'])[['attacks','benign','recall','fpr']].mean()
        for m,label in LABELS.items():
            rows.append([name,label]+[pair(p.loc[(w,scope,m)]) for scope in ['all','paired'] for w in [1,5]])
    write(DEST,'contexts',rows)
    plt.rcParams.update({'font.size':10,'pdf.fonttype':42})
    fig,axs=plt.subplots(1,2,figsize=(9.6,4.2),sharey=True)
    for ax,k,title in zip(axs,['recall','fpr'],['Recall gap (percentage points)','False-positive gap (percentage points)']):
        for i,(c,name) in enumerate(CAPS.items()):
            if i%2==0:ax.axhspan(i*3-.5,i*3+2.5,color='#EFF4F6')
            for j,m in enumerate(MODELS):
                for sample,offset,color,mark in [('original',-.14,'#12675c','o'),('fresh',.14,'#a33f14','D')]:
                    r=q.loc[(sample,c,m,k)]
                    y=3*i+j+offset
                    ax.plot([100*r.gap_lo,100*r.gap_hi],[y,y],color=color,lw=1.4)
                    ax.scatter(100*r.gap,y,c=color,s=19,marker=mark,zorder=3)
        ax.axvline(0,color='#455369',lw=.9,ls='--')
        ax.spines[:].set_visible(False)
        ax.set_xlim(-103,103);ax.set_xticks([-100,-50,0,50,100]);ax.set_ylim(8.5,-.5)
        ax.tick_params(length=0,pad=4)
        ax.set_title(title,weight='bold')
    axs[0].set_yticks(range(9),[f'{n}   /   {m}' for n in CAPS.values() for m in LABELS.values()])
    fig.legend(handles=[Line2D([],[],marker='o',ls='',color='#12675c',label='Original'),Line2D([],[],marker='D',ls='',color='#a33f14',label='New time bins')],loc='lower center',ncol=2,frameon=False)
    fig.tight_layout(rect=[0,.06,1,1])
    fig.savefig(DEST/'weight_gap.pdf',bbox_inches='tight',metadata={'CreationDate':None})
if __name__=='__main__': main()
