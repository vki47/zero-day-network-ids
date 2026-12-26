"""Read-only arithmetic checks for the combined study. Python 3.10+, standard library."""
import csv
import hashlib
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results/combined'
DATASETS = ['NF-BoT-IoT-v3', 'NF-ToN-IoT-v3', 'NF-CSE-CIC-IDS2018-v3']
MODELS = ['EGraphSAGE','Autoencoder','IsolationForest']
SEEDS = ['7','19','43']
FAMILIES = ['Exploits','Fuzzers','Generic','Reconnaissance']
def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def same(a,b,key):
    check(math.isclose(float(a),float(b),abs_tol=1e-12,rel_tol=1e-12),f'{key}: {a} != {b}')

def read(name):
    with (OUT/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def index(name,keys,count=None):
    rows=read(name)
    tab={tuple(r[k] for k in keys.split()):r for r in rows}
    check(len(tab)==len(rows) and (count is None or len(rows)==count),name+' count or duplicate key')
    return tab

def source():
    means=index('ttl_means.csv','model features partition',12)
    counts=index('source_counts.csv','model features partition held_out seed',144)
    baseline=index('../metrics.csv','model partition held_out seed operating_point',720)
    reduced=index('ttl.csv','model partition held_out seed',72)
    for m in MODELS:
        for v in ('Full','Reduced'):
            for p in ('test','later'):
                totals=[0.,0.]
                for family in FAMILIES:
                    for seed in SEEDS:
                        k=(m,p,family,seed)
                        row=baseline[k+('FPR0.01',)] if v=='Full' else reduced[k]
                        c=counts[m,v,p,family,seed]
                        for col in ('benign','fp','unseen_n'):
                            check(int(c[col])==int(row[col]),str(k))
                        same(c['cutoff'],row['threshold'],k)
                        for j,(metric,num,den) in enumerate([('unseen_recall','unseen_tp','unseen_n'),('fpr','fp','benign')]):
                            rate=int(c[num])/int(c[den])
                            check(0<=rate<=1,str(k))
                            same(rate,row[metric],k)
                            totals[j]+=rate
                for key,t in zip(['unseen_recall','fpr'],totals):
                    same(t/12,means[m,v,p][key],(m,v,p))
    print('PASS  144 source operating points and 12 full/reduced means')
    return {(m,s):float(baseline[m,'test','Exploits',s,'FPR0.01']['threshold']) for m in MODELS for s in SEEDS}

def transfer(cuts):
    ranks=index('rank_sums.csv','dataset model seed window',817*9)
    auc=index('ranking.csv','dataset model seed',27)
    per=index('external_by_seed.csv','dataset model seed block',108)
    means=index('external_means.csv','dataset model block',36)
    exc=index('selection_by_class.csv','dataset block label',18)
    n_total=0
    for d in DATASETS:
        support=index(d+'_support.csv','block',3)
        w=index(d+'_minutes.csv','model seed window')
        windows=defaultdict(set)
        for (m,s,t),row in w.items():
            check((m,s) in cuts and (row['block'],) in support,d)
            same(row['threshold'],cuts[m,s],(d,m,s))
            windows[row['block']].add(t)
        all_times=set.union(*windows.values())
        check(len(w)==9*len(all_times)==9*sum(map(len,windows.values())),d+' window coverage')
        windows['pooled']=all_times
        for block,times in windows.items():
            rates=defaultdict(list)
            for m in MODELS:
                for seed in SEEDS:
                    k=(d,m,seed,block)
                    counts=[0]*4
                    pos=neg=aw=bw=0
                    for t in times:
                        row=w[m,seed,t]
                        ns=[int(row[c]) for c in ['tp','fp','fn','tn']]
                        check(min(ns)>=0 and (block=='pooled' or row['block']==block),str(k))
                        counts=[a+b for a,b in zip(counts,ns)]
                        a,b=ns[0]+ns[2],ns[1]+ns[3]
                        ref=w[MODELS[0],SEEDS[0],t]
                        check(a==int(ref['tp'])+int(ref['fn']) and b==int(ref['fp'])+int(ref['tn']) and ref['block']==row['block'],d+' class support')
                        aw+=a>0
                        bw+=b>0
                        if block=='pooled':
                            rank=ranks[d,m,seed,t]
                            pos+=int(rank['positive_rank2'])
                            neg+=int(rank['negative_rank2'])
                    tp,fp,fn,tn=counts
                    a,b=tp+fn,fp+tn
                    r=per[k]
                    check(counts==[int(r[c]) for c in ['tp','fp','fn','tn']],str(k))
                    same(tp/a,r['recall'],k)
                    same(fp/b,r['fpr'],k)
                    rates[m].append((tp/a,fp/b))
                    if block=='pooled':
                        check(pos+neg==(a+b)*(a+b+1),d+' doubled ranks')
                        same((pos-a*(a+1))/(2*a*b),auc[d,m,seed]['auc'],k)
                r=means[d,m,block]
                for key,value in [('attacks',a),('benign',b),('windows',len(times)),('attacks_minutes',aw),('benign_minutes',bw)]:
                    same(value,r[key],(d,m,key))
                for metric,vals in zip(['recall','fpr'],zip(*rates[m])):
                    for suffix,val in [('',sum(vals)/3),('_min',min(vals)),('_max',max(vals))]:
                        same(val,r[metric+suffix],(d,m,block,metric))
            if block!='pooled':
                r=support[block,]
                e=[exc[d,block,y] for y in ('0','1')]
                for field in ('selected','crossing','retained'):
                    same(sum(int(x[field]) for x in e),r[field],field)
                check(a==int(e[1]['retained'])==int(r['attacks']) and b==int(e[0]['retained']),d)
                check(int(r['selected'])-sum(int(r[c]) for c in ['crossing','duplicates','overlap'])==a+b==int(r['retained']) and int(r['minutes'])==len(times),d)
            else:
                n_total+=a+b
                print(f'PASS  {d}  {a:,} attacks, {b:,} benign, {len(times)} minutes')
    check(n_total==2958712,'Unexpected total')
    print('PASS  81 sample and 27 pooled evaluations, 36 mean/range rows, 27 AUROCs')

def extended():
    import subprocess
    import tempfile
    import shutil
    import pandas as pd
    with tempfile.TemporaryDirectory() as staging:
        copy=Path(staging)
        for line in (ROOT/'SHA256SUMS-v1.0.0.txt').read_text().splitlines():
            name=line.split('  ',1)[1]
            (copy/name).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,copy/name)
        generated=['results/combined/'+x+'.csv' for x in ('ttl_means','external_means','external_by_seed')]
        generated+=['paper/Combined/'+x+'_rows.tex' for x in ('transfer','support','ranking','ttl')]
        for name in generated:
            (copy/name).unlink()
        for args in (['src/combined_verify.py','--tables'],['src/combined_tables.py']):
            subprocess.run([sys.executable,*args],cwd=copy,check=True,stdout=subprocess.DEVNULL)
        for name in generated:
            if name.endswith('.csv'):
                pd.testing.assert_frame_equal(pd.read_csv(copy/name),pd.read_csv(ROOT/name),check_exact=False,rtol=1e-12,atol=1e-12)
            else:
                check((copy/name).read_text()==(ROOT/name).read_text(),name+' differs')
        print('PASS  Rebuilt 3 CSVs including bootstrap intervals and 4 LaTeX tables in a temporary folder')

def main():
    check(sys.argv[1:] in ([],['--extended']),'Usage: python verify_release.py [--extended]')
    files=(ROOT/'SHA256SUMS-v1.0.0.txt').read_text().splitlines()
    check(len(files)>30,'Incomplete release manifest')
    for line in files:
        expected,name=line.split('  ',1)
        path=(ROOT/name).resolve()
        check(path.is_relative_to(ROOT) and hashlib.sha256(path.read_bytes()).hexdigest()==expected,'Hash mismatch: '+name)
    print('PASS ',len(files),'release file hashes')
    transfer(source())
    if '--extended' in sys.argv: extended()
    print('Aggregate checks only. No model execution or independent replication.')
if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,ZeroDivisionError) as error:
        sys.exit(f'FAILED: {error}')
