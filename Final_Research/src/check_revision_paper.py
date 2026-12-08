"""Render every revised IEEE page and check text, bounds and source preservation."""
from pathlib import Path
from runtime_setup import configure_runtime
configure_runtime()
import json,hashlib,re
import pymupdf as fitz
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'qa/revision_20261208'

def main():
    OUT.mkdir(exist_ok=True);pdf=fitz.open(ROOT/'paper/Revision_20261208/Revised_IEEE_Paper.pdf')
    text='\n'.join(p.get_text() for p in pdf)
    assert 'Vignesh Suresh and Rithish Kumaran J' in text
    assert 'Machine Learning and Algorithms Course Project' not in text
    assert '\ufffd' not in text and '¿' not in text and '??' not in text
    assert 'MIN_TTL' in text and '61' in text
    compact=re.sub(r'\s+','',text)
    assert 'NF-ToN-IoT' in compact and 'NF-CSE-CIC-IDS2018' in compact
    assert 'MLP' in text and 'Rewired' in text
    assert all(f'[{i}]' in text for i in range(1,23))
    assert 'Overfull' not in (ROOT/'paper/Revision_20261208/Revised_IEEE_Paper.log').read_text()
    bounds=[];tables={};images=[]
    for i,p in enumerate(pdf,1):
        for w in p.get_text('words'):
            if w[0]<20 or w[2]>p.rect.width-20 or w[1]<15 or w[3]>p.rect.height-15:bounds.append((i,w[:4],w[4]))
        for name in ['TABLE IV','TABLE IX','TABLE X','TABLE XV']:
            if re.search(r'^'+re.escape(name)+r'$',p.get_text(),re.M):tables[name]=i
        path=OUT/f'page-{i}.png';p.get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(path);images.append(path)
    assert not bounds,bounds
    for start in range(0,len(images),4):
        sheet=Image.new('RGB',(1240,1640),'#dddddd');draw=ImageDraw.Draw(sheet)
        for j,path in enumerate(images[start:start+4]):
            im=Image.open(path).convert('RGB');im.thumbnail((600,790));x=(j%2)*620+10;y=(j//2)*820+25
            sheet.paste(im,(x,y));draw.text((x,y-18),f'Page {start+j+1}',fill='black')
        sheet.save(OUT/f'contact-{start+1}-{min(start+4,len(images))}.png')
    originals=[]
    for name in ['IEEE_Formatted_Paper.pdf','Final_Draft.pdf','Final_Draft.docx','Final_Draft.md']:
        a=(ROOT/'paper'/name).read_bytes();b=(ROOT/'qa/pre_revision_20261208'/name).read_bytes()
        assert a==b,name;originals.append(name)
    result=dict(pages=len(pdf),text_and_reference_checks=True,no_overfull_boxes=True,word_bounds_checks=True,original_deliverables_preserved=originals,important_table_pages=tables,visual_inspection='Rendered pages require visual review; no automated claim of visual approval')
    (OUT/'checks.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))

if __name__=='__main__':main()
