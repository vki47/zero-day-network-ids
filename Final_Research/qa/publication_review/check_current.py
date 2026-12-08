"""Independent publication checks, without regenerating experimental outputs."""
import sys,json,re,zipfile,hashlib,urllib.request
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'src'))
from runtime_setup import configure_runtime
configure_runtime()
import numpy as np,pandas as pd
from sklearn.metrics import average_precision_score
import fitz
from PIL import Image,ImageOps,ImageDraw
out=root/'qa/publication_review'
refs=json.loads((root/'references/verified_references.json').read_text())
md=(root/'paper/Final_Draft.md').read_text(encoding='utf-8')
body=md.split('## References')[0]
citations={int(n) for group in re.findall(r'\[([\d,]+)\]',body) for n in group.split(',')}
assert len(refs)==20 and citations==set(range(1,21))
assert len(re.findall(r'^@', (root/'references/references.bib').read_text(),re.M))==20
metrics=pd.read_csv(root/'results/metrics.csv')
checked=0
for (family,seed,model),group in metrics.groupby(['held_out','seed','model']):
    scores=pd.read_csv(root/'results/scores'/f'{family}_{seed}_{model}.csv.gz')
    cal=np.sort(scores[(scores.partition=='calibration')&(scores.Label==0)].score.to_numpy())
    for _,row in group.iterrows():
        part=scores[scores.partition==row.partition]
        y=part.Label.to_numpy().astype(bool); pred=part.score.to_numpy()>row.threshold
        for key,value in {'tp':(pred&y).sum(),'fp':(pred&~y).sum(),'tn':(~pred&~y).sum(),'fn':(~pred&y).sum()}.items():assert int(row[key])==int(value)
        assert np.isclose(row.ap,average_precision_score(y,part.score),rtol=1e-10,atol=1e-10)
        if row.operating_point.startswith('FPR'):
            alpha=float(row.operating_point[3:]); k=int(np.ceil((len(cal)+1)*(1-alpha)))
            threshold=cal[k-1] if k<=len(cal) else np.inf
            assert np.isclose(row.threshold,threshold,rtol=1e-10,atol=1e-10)
        checked+=1
assert checked==720
before=(out/'before_review.md').read_text(encoding='utf-8')
oldtables=re.findall(r'^\|.*\|$',before,re.M);newtables=re.findall(r'^\|.*\|$',md,re.M)
assert newtables[:len(oldtables)]==oldtables, 'Previously reported tables changed.'
page_report={}
for name,path in [('pdf',root/'paper/Final_Draft.pdf'),('docx',out/'docx/Final_Draft.pdf')]:
    doc=fitz.open(path);rows=[];folder=out/name;folder.mkdir(exist_ok=True)
    for n,page in enumerate(doc):
        if name=='pdf':page.get_pixmap(matrix=fitz.Matrix(1.7,1.7)).save(folder/f'page-{n+1}.png')
        blocks=page.get_text('blocks')
        bad=[list(b[:4]) for b in blocks if b[0]<20 or b[2]>page.rect.width-20 or b[1]<15 or b[3]>page.rect.height-15]
        rows.append({'page':n+1,'text_chars':len(page.get_text()),'out_of_bounds_blocks':bad})
    text='\n'.join(p.get_text() for p in doc)
    assert all(f'[{n}]' in text for n in range(1,21))
    assert '\ufffd' not in text
    page_report[name]=rows
    for start in range(0,len(doc),4):
        tiles=[]
        for n in range(start,min(start+4,len(doc))):
            im=Image.open(folder/f'page-{n+1}.png').convert('RGB'); im.thumbnail((600,780))
            tile=Image.new('RGB',(620,820),'#dddddd');tile.paste(im,((620-im.width)//2,25));ImageDraw.Draw(tile).text((15,800),f'{name}: page {n+1}',fill='black');tiles.append(tile)
        sheet=Image.new('RGB',(1240,1640),'white')
        for j,tile in enumerate(tiles):sheet.paste(tile,((j%2)*620,(j//2)*820))
        sheet.save(out/f'{name}-overview-{start//4+1}.png')
report={'date':'2026-10-03','cited_references':20,'recomputed_metric_rows':checked,'previous_tables_unchanged':True,'pages':page_report,'similarity_service_used':False,'author_submission_details':'left unfilled at user request'}
(out/'checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='pages'}));print({k:len(v) for k,v in page_report.items()})
