"""Independent score arithmetic, window bootstrap and publication figures."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
from runtime_setup import configure_runtime
configure_runtime()
import numpy as np,pandas as pd,json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.metrics import average_precision_score,precision_recall_curve
MODELS=['IsolationForest','Autoencoder','EGraphSAGE','EdgeMLP','RewiredSAGE']
NAMES={'IsolationForest':'Isolation Forest','Autoencoder':'Autoencoder','EGraphSAGE':'E-GraphSAGE','EdgeMLP':'Edge-only MLP','RewiredSAGE':'Rewired E-GraphSAGE'}

def savefig(name):
    plt.tight_layout();plt.savefig(ROOT/'figures'/f'{name}.png',dpi=200,bbox_inches='tight');plt.savefig(ROOT/'figures'/f'{name}.pdf',bbox_inches='tight');plt.close()

def main():
    (ROOT/'figures').mkdir(exist_ok=True)
    cfg=json.loads((ROOT/'configs/benchmark.json').read_text());m=pd.read_csv(ROOT/'results/metrics.csv')
    testcounts=pd.read_csv(ROOT/'data/split_counts.csv');testcounts=testcounts[testcounts.partition=='test'].set_index('Attack').rows.to_dict()
    supported=[f for f in cfg['held_out_families'] if testcounts.get(f,0)>=20]
    summary=m.groupby(['held_out','model','partition','operating_point']).agg(unseen_recall_mean=('unseen_recall','mean'),unseen_recall_sd=('unseen_recall','std'),known_recall_mean=('known_recall','mean'),fpr_mean=('fpr','mean'),fpr_sd=('fpr','std'),precision_mean=('precision','mean'),f1_mean=('f1','mean'),ap_mean=('ap','mean'),ap_sd=('ap','std'),seeds=('seed','nunique'),unseen_n=('unseen_n','first'),benign_n=('benign','first')).reset_index()
    summary['supported_primary_family']=summary.held_out.isin(supported)
    summary.to_csv(ROOT/'results/summary.csv',index=False)
    macro=summary[summary.held_out.isin(supported)].groupby(['model','partition','operating_point'])[['unseen_recall_mean','known_recall_mean','fpr_mean','precision_mean','f1_mean','ap_mean']].mean().reset_index()
    macro.to_csv(ROOT/'results/macro_supported_families.csv',index=False)
    verified=0;boot=[];paired=[];familyap=[];window_metrics=[];rng=np.random.default_rng(20261001)
    cached={}
    for (f,seed,name),group in m.groupby(['held_out','seed','model']):
        s=pd.read_csv(ROOT/'results/scores'/f'{f}_{seed}_{name}.csv.gz')
        cal=s[(s.partition=='calibration')&(s.Label==0)].score.to_numpy()
        for _,row in group.iterrows():
            q=s[s.partition==row.partition];pred=q.score.to_numpy()>row.threshold;y=q.Label.to_numpy().astype(bool)
            assert int((pred&y).sum())==row.tp and int((pred&~y).sum())==row.fp
            assert int((~pred&y).sum())==row.fn and int((~pred&~y).sum())==row.tn
            if row.operating_point.startswith('FPR'):
                alpha=float(row.operating_point[3:]);rank=int(np.ceil((len(cal)+1)*(1-alpha)))-1
                assert np.isclose(np.sort(cal)[rank],row.threshold,rtol=1e-12,atol=1e-12)
            assert np.isclose(average_precision_score(y,q.score),row.ap,atol=1e-12)
            verified+=1
        for partition in ['test','later']:
            row=group[(group.partition==partition)&(group.operating_point=='FPR0.01')].iloc[0]
            q=s[s.partition==partition].copy();q['prediction']=q.score>row.threshold;q['unseen']=q.Attack==f;q['benign']=q.Label==0
            q['utp']=q.prediction&q.unseen;q['bfp']=q.prediction&q.benign
            counts=q.groupby('window')[['utp','unseen','bfp','benign']].sum().astype(float)
            counts['held_out']=f;counts['seed']=seed;counts['model']=name;counts['partition']=partition
            window_metrics.append(counts.reset_index())
            cached[(f,seed,name,partition)]=counts[['utp','unseen','bfp','benign']]
            fam=q[q.unseen|q.benign]
            familyap.append({'held_out':f,'seed':seed,'model':name,'partition':partition,'unseen_vs_benign_ap':average_precision_score(fam.unseen,fam.score) if fam.unseen.any() else np.nan})
    pd.DataFrame(familyap).to_csv(ROOT/'results/unseen_vs_benign_ap.csv',index=False)
    wm=pd.concat(window_metrics,ignore_index=True);wm.to_csv(ROOT/'results/window_confusion_counts.csv',index=False)
    for (f,name,partition),g in wm.groupby(['held_out','model','partition']):
        c=g.groupby('window')[['utp','unseen','bfp','benign']].mean().to_numpy()
        draws=rng.integers(0,len(c),(cfg['bootstrap_replicates'],len(c)))
        totals=c[draws].sum(1);valid=totals[:,1]>0
        recall=totals[valid,0]/totals[valid,1];fpr=totals[:,2]/np.maximum(totals[:,3],1)
        boot.append({'held_out':f,'model':name,'partition':partition,'recall_low':np.quantile(recall,.025),'recall_high':np.quantile(recall,.975),'fpr_low':np.quantile(fpr,.025),'fpr_high':np.quantile(fpr,.975),'windows':len(c),'unseen_windows':int((c[:,1]>0).sum()),'valid_bootstrap_replicates':int(valid.sum()),'note':'descriptive conditional cluster bootstrap; not campaign-independent coverage'})
    pd.DataFrame(boot).to_csv(ROOT/'results/window_bootstrap_intervals.csv',index=False)
    for f in supported:
        primary=wm[(wm.held_out==f)&(wm.partition=='test')]
        tables={name:primary[primary.model==name].groupby('window')[['utp','unseen']].mean().sort_index().to_numpy() for name in MODELS}
        c=tables['EGraphSAGE'];draws=rng.integers(0,len(c),(cfg['bootstrap_replicates'],len(c)))
        for control in ['EdgeMLP','RewiredSAGE']:
            a=c[draws].sum(1);b=tables[control][draws].sum(1);valid=(a[:,1]>0)&(b[:,1]>0)
            delta=a[valid,0]/a[valid,1]-b[valid,0]/b[valid,1]
            paired.append({'held_out':f,'comparison':f'EGraphSAGE minus {control}','delta':c[:,0].sum()/c[:,1].sum()-tables[control][:,0].sum()/tables[control][:,1].sum(),'low':np.quantile(delta,.025),'high':np.quantile(delta,.975),'valid_replicates':int(valid.sum())})
    pd.DataFrame(paired).to_csv(ROOT/'results/paired_topology_deltas.csv',index=False)
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'font.family':'DejaVu Sans'})
    # Primary family comparison with visible denominators.
    main=summary[(summary.partition=='test')&(summary.operating_point=='FPR0.01')]
    families=[f for f in cfg['held_out_families'] if f in main.held_out.unique()]
    mat=main.pivot(index='held_out',columns='model',values='unseen_recall_mean').reindex(index=families,columns=MODELS)
    fig,ax=plt.subplots(figsize=(8,5));im=ax.imshow(mat.to_numpy()*100,vmin=0,vmax=100,cmap='Blues')
    ax.set_xticks(range(5),['IF','AE','E-SAGE','MLP','Rewired'],fontsize=9)
    ax.set_yticks(range(len(families)),[f'{f} (n={testcounts[f]})'+(' *' if testcounts[f]<20 else '') for f in families])
    for i in range(len(families)):
        for j in range(5):ax.text(j,i,f'{mat.iloc[i,j]*100:.1f}',ha='center',va='center',color='white' if mat.iloc[i,j]>.55 else 'black')
    fig.colorbar(im,ax=ax,label='Unseen recall (%)');ax.set_title('Held-out family recall at nominal 1% calibration FPR\nMean of 3 model seeds; * sparse exploratory family')
    savefig('family_recall')
    vals=macro[macro.operating_point=='FPR0.01'];fig,axes=plt.subplots(1,2,figsize=(9,4))
    for k,metric in enumerate(['unseen_recall_mean','fpr_mean']):
        for i,partition in enumerate(['test','later']):
            a=vals[vals.partition==partition].set_index('model').reindex(MODELS)
            axes[k].bar(np.arange(5)+(i-.5)*.36,a[metric]*100,width=.36,label='Primary test' if partition=='test' else 'Later windows')
        axes[k].set_xticks(range(5),['IF','AE','E-SAGE','MLP','Rewired']);axes[k].set_ylabel('Unseen recall (%)' if k==0 else 'Benign FPR (%)')
    axes[1].axhline(1,color='black',linestyle='--',linewidth=1,label='Nominal target');axes[1].legend(fontsize=8)
    fig.suptitle('Transfer to chronologically later windows\nMacro average over four supported families')
    savefig('calibration_transfer')
    fig,ax=plt.subplots(figsize=(7,4));colors=plt.get_cmap('tab10').colors
    for j,name in enumerate(MODELS[:3]):
        for seed in cfg['model_seeds']:
            q=pd.read_csv(ROOT/'results/scores'/f'Exploits_{seed}_{name}.csv.gz');q=q[q.partition=='test']
            p,r,_=precision_recall_curve(q.Label,q.score);ax.plot(r,p,color=colors[j],alpha=.55,label=NAMES[name] if seed==7 else None)
    ax.set(xlabel='Recall of all attacks',ylabel='Precision',title='Primary-test PR curves in the Exploits-held-out fold\nAll three seeds shown; no best-seed selection',xlim=(0,1),ylim=(0,1.02));ax.legend(fontsize=9)
    savefig('precision_recall')
    cost=pd.read_csv(ROOT/'results/costs.csv');fig,ax=plt.subplots(figsize=(7,4));c=cost.groupby('model').fit_seconds.agg(['mean','std']).reindex(MODELS)
    ax.bar(range(5),c['mean'],yerr=c['std'],capsize=3);ax.set_xticks(range(5),['IF','AE','E-SAGE','MLP','Rewired']);ax.set(ylabel='Fit and selection time (seconds)',title='CPU training cost across completed folds and seeds')
    savefig('training_cost')
    fig,axes=plt.subplots(1,2,figsize=(9,4))
    for name in ['Autoencoder','EGraphSAGE']:
        h=pd.read_csv(ROOT/'results/training'/f'Exploits_7_{name}.csv');axes[0].plot(h.epoch,h.train_loss,label=NAMES[name]);axes[1].plot(h.epoch,h.development_criterion,label=NAMES[name])
    axes[0].set(xlabel='Epoch',ylabel='Training objective',title='Different objectives; scales differ');axes[1].set(xlabel='Epoch',ylabel='Development criterion',title='AE MSE and E-SAGE AP');axes[0].legend(fontsize=8);axes[1].legend(fontsize=8)
    savefig('training_curves')
    # Immutable facts used by manuscript builder.
    facts={'verified_metric_rows':verified,'completed_folds':sorted(m.held_out.unique()),'primary_supported_families':supported,'not_estimable':['Analysis'],'seeds':cfg['model_seeds'],'trained_checkpoints':len(list((ROOT/'models').glob('*.pt')))+len(list((ROOT/'models').glob('*.joblib')))-1,'test_rows':int((pd.read_csv(ROOT/'data/split_counts.csv').query("partition == 'test'").rows).sum()),'integrity_checks':'All saved confusion matrices, AP values and benign rank thresholds recomputed from per-flow scores.','uncertainty':'Seeds share data and folds share test rows. Window bootstrap is descriptive, conditional on fitted models; campaign independence is not established.'}
    (ROOT/'results/analysis_verification.json').write_text(json.dumps(facts,indent=2))
    print(json.dumps(facts,indent=2));print(macro.to_string(index=False))
if __name__=='__main__':main()
