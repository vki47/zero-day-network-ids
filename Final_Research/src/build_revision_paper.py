"""Build a cover-free IEEE manuscript from measured, verified blocks.

The historical PDFs remain unchanged. Requires completed verify_revision.py.
"""
from pathlib import Path
from runtime_setup import configure_runtime
configure_runtime()
import json,re
from build_manuscript import blocks,REFERENCES
from paper_equations import LATEX,key
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'paper/Revision_20261208'

def escape(t):
    mapping={'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_\allowbreak{}','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}','>':r'\textgreater{}','<':r'\textless{}'}
    return ''.join(mapping.get(c,c) for c in str(t))

def body(t):
    chunks=re.split(r'(\[[\d,]+\]|\b[0-9a-f]{64}\b)',t)
    result=[]
    for part in chunks:
        if re.fullmatch(r'\[[\d,]+\]',part):result.append(r'\cite{'+','.join('ref'+n for n in part[1:-1].split(','))+'}')
        elif re.fullmatch(r'[0-9a-f]{64}',part):result.append(r'\texttt{\seqsplit{'+part+'}}')
        else:result.append(escape(part))
    rendered=''.join(result)
    rendered=re.sub(r'Tables (\d+) and (\d+)',lambda m:'Tables~\\ref{table:'+m[1]+'} and~\\ref{table:'+m[2]+'}',rendered)
    rendered=re.sub(r'Table (\d+)',lambda m:'Table~\\ref{table:'+m[1]+'}',rendered)
    rendered=re.sub(r'Section (\d+[.]\d+)',lambda m:'Section~\\ref{section:'+m[1]+'}',rendered)
    return rendered

def main():
    OUT.mkdir(exist_ok=True);b=blocks(include_revision=True)
    # Revise passages whose scope changes with the newly executed experiments.
    edited=[]
    for kind,v in b:
        if kind=='text' and v.startswith('An intrusion detector may recognize'):
            v=v.replace('These findings distinguish successful family detection from reliable threshold transfer and clarify what topology controls can establish.', 'A post-review one-feature decision stump, selected on development data, reproduces 100% primary recall with zero observed false alarms using only MIN_TTL. Additional exploratory tests include stronger baselines, three fresh window selections, context interventions, oracle rolling calibration and common-feature tabular transfer to two external captures. Source thresholds fail badly on the external captures; oracle recalibration loses most attack recall.')
        if kind=='text' and v.startswith('We replayed all '):
            v=v.replace('on the primary test','on development, calibration, primary-test and later-window partitions')
        if kind=='text' and v.startswith('The same procedure is repeated'):
            v+=' Benign-only fitting is identical across family folds; these folds only change which attack recall denominator is reported.'
        if kind=='text' and v.startswith('The data lineage begins'):
            v=v.replace('or evaluate a drift-adaptation algorithm','; the rolling diagnostic added in the revision uses oracle benign labels')
            v=v.replace('drift ;','drift;')
        if kind=='text' and v.startswith('Later traffic exposes'):
            v=v.replace('this experiment cannot identify their precise cause','the context interventions in Section 7.9 investigate one component without identifying every source of temporal change')
        if kind=='text' and v.startswith('On the retained NF-UNSW'):
            e=__import__('pandas').read_csv(ROOT/'results/revision_20261208/external_metrics.csv')
            q=e[(e.model=='RandomForest')&(e.calibration=='source_threshold')]
            low=100*q.groupby('target').fpr.mean().min();high=100*q.groupby('target').fpr.mean().max()
            v=f'A development-selected single MIN_TTL split reproduces 100% supported-family primary recall with zero observed false alarms on the retained NF-UNSW-NB15-v3 sample. Random forest and kNN also saturate this primary recall measure. Added chronological random-forest runs retain high within-capture recall, but common-feature transfer to two external captures produces {low:.2f}% to {high:.2f}% mean benign false alarms at source thresholds. Oracle target recalibration trades false-alarm reduction for a collapse in recall, while target ranking is poor. For the original graph checkpoints, removing attack context barely changes the later-window FPR, and the tested oracle rolling rule worsens it. The contribution is an auditable account of benchmark-specific separation and transfer failure. It does not establish broad unseen-attack detection, campaign-disjoint generalization or external graph validity.'
        if kind=='text' and v.startswith('The results show why unseen-family recall'):
            v='The one-feature TTL result changes the interpretation of the saturated primary recall: endpoint-associated traffic signatures suffice for this sample, so deep or graph representation learning is unnecessary to reach that result. The new supervised random forest provides a stronger architecture comparator, and the benign-only kNN result shows that saturation is not unique to known-attack supervision. Cross-capture tabular transfer fails despite this within-capture success. These observations support an audit of benchmark specificity rather than a claim of a broadly capable unseen-attack detector.'
        if kind=='text' and v.startswith('NF-UNSW-NB15-v3 is available'):
            v+=' The revision adds checkpointed tabular baselines, official external archive checksums, per-flow transfer scores, split sensitivity, context interventions and verification of 640 additional metric rows. Verification scripts preserve round-trip floating-point score precision. All 168 context interventions are replayed, all 28 feature ablations are refitted, and the four selected TTL stumps have separately checked leaf scores. These software checks do not constitute independent laboratory replication.'
        edited.append((kind,v))
    b=edited
    # Keep a plain-text version alongside the actual IEEE TeX source.
    md=[]
    for kind,v in b:
        if kind=='title':md.append('# '+v)
        elif kind=='heading':md.append('## '+v)
        elif kind=='table':
            caption,heads,rows=v
            md.extend([caption,'| '+' | '.join(heads)+' |','| '+' | '.join(['---']*len(heads))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows])
        elif kind=='figure':name,caption=v;md.append(f'![{caption}](../../figures/{name}.png)\n\n{caption}')
        elif kind=='equation':md.append('```text\n'+v+'\n```')
        else:md.append(v)
    (OUT/'Revised_Manuscript.md').write_text('\n\n'.join(md),encoding='utf-8')
    title=next(v for k,v in b if k=='title');authors=next(v for k,v in b if k=='authors')
    tex=[r'\documentclass[conference]{IEEEtran}',r'\usepackage[T1]{fontenc}',r'\usepackage{amsmath,graphicx,booktabs,tabularx,array,seqsplit,xurl,dblfloatfix}',r'\usepackage[hidelinks]{hyperref}',r'\usepackage{placeins}',r'\newcolumntype{Y}{>{\raggedright\arraybackslash}X}',r'\setlength{\emergencystretch}{1em}',r'\title{'+escape(title)+'}',r'\author{\IEEEauthorblockN{'+escape(authors)+'}}',r'\begin{document}',r'\maketitle']
    abstract=False;refs=False
    for kind,v in b:
        if kind in ['title','subtitle','authors']:continue
        if kind=='heading' and v=='Abstract':abstract=True;tex.append(r'\begin{abstract}');continue
        if kind=='text' and abstract:
            tex.extend([body(v),r'\end{abstract}']);abstract=False;continue
        if kind=='text' and v.startswith('Keywords:'):
            tex.extend([r'\begin{IEEEkeywords}',escape(v[len('Keywords: '):]),r'\end{IEEEkeywords}']);continue
        if kind=='heading':
            if v=='References':tex.extend([r'\FloatBarrier',r'\begin{thebibliography}{20}']);refs=True;continue
            subsection=bool(re.match(r'^\d+[.]\d+ |^7 [1-5] ',v))
            clean=re.sub(r'^\d+(?:[.]\d+| \d+)?\s+','',v)
            tex.append(('\\subsection{' if subsection else '\\section{')+escape(clean)+'}')
            number=re.match(r'^(\d+(?:[.]\d+| \d+)?)\s',v)
            if number:tex.append(r'\label{section:'+number[1].replace(' ','.')+'}')
            continue
        if kind=='text':tex.extend([body(v),'']);continue
        if kind=='reference':
            n=re.match(r'^\[(\d+)\]',v)[1];label,url=v.rsplit(' ',1)
            tex.append(r'\bibitem{ref'+n+'}'+escape(re.sub(r'^\[\d+\] ','',label))+r' \url{'+url+'}');continue
        if kind=='equation':
            eq=LATEX[key(v)][1:-1]
            if key(v)=='update':
                eq=r'\begin{aligned}h_v^{(k)}=\mathrm{ReLU}\big(&W_{\mathrm{update}}^{(k)}[h_v^{(k-1)}\\ &\Vert\mathrm{mean}_u\,m_{uv}^{(k)}]+b_{\mathrm{update}}^{(k)}\big)\end{aligned}'
            tex.append(r'\begin{equation}'+eq+r'\end{equation}');continue
        if kind=='table':
            cap,heads,rows=v;number=re.match(r'Table (\d+)',cap)[1];cap=re.sub(r'^Table \d+ ','',cap)
            wide=len(heads)>=5;env='table*' if wide else 'table';width=r'\textwidth' if wide else r'\columnwidth'
            tex.extend(['\\begin{'+env+'}[!t]',r'\centering',r'\caption{'+escape(cap)+'}',r'\label{table:'+number+'}',r'\small',r'\setlength{\tabcolsep}{4pt}',r'\renewcommand{\arraystretch}{1.15}',r'\begin{tabularx}{'+width+'}{'+'Y'*len(heads)+'}',r'\toprule',' & '.join(r'\textbf{'+escape(x)+'}' for x in heads)+r' \\',r'\midrule'])
            tex.extend(' & '.join(escape(x) for x in row)+r' \\' for row in rows)
            tex.extend([r'\bottomrule',r'\end{tabularx}','\\end{'+env+'}']);continue
        if kind=='figure':
            name,cap=v;cap=re.sub(r'^Figure \d+ ','',cap)
            tex.extend([r'\begin{figure*}[!t]',r'\centering',r'\includegraphics[width=.84\textwidth]{../../figures/'+name+'.pdf}',r'\caption{'+escape(cap)+'}',r'\end{figure*}'])
    assert refs
    tex.extend([r'\end{thebibliography}',r'\end{document}'])
    (OUT/'Revised_IEEE_Paper.tex').write_text('\n'.join(tex)+'\n',encoding='utf-8')
    # A reproducible bibliography verification record, not a claim that all URLs returned full text.
    audit=[]
    for i,(citation,url) in enumerate(REFERENCES,1):
        status='Bibliographic record and relevant abstract/source checked'
        evidence=url
        if i==8:evidence='https://about.uq.edu.au/experts-publication/24474/4748?page=0'
        if i in [15,20]:status='DOI metadata checked; publisher/full-text access limited'
        audit.append(dict(source_id=i,citation=citation,url=url,checked='2026-12-08',evidence=evidence,status=status))
    (OUT/'Reference_Audit.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
    print('Revised manuscript source written:',OUT)

if __name__=='__main__':main()
