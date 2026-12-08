from pathlib import Path
import json, re, subprocess, xml.etree.ElementTree as ET, hashlib
from pypdf import PdfReader
from PIL import Image, ImageDraw
import pdfplumber
root = Path(__file__).resolve().parents[1]
out = root/'paper/Publication_Review_Ready'
qa = root/'qa/publication_ready_20261009'
render = qa/'render'
pdf = out/'Review_Manuscript.pdf'
reader = PdfReader(pdf)
text = '\n'.join(p.extract_text() for p in reader.pages)
assert 'Vignesh Suresh' in text and 'Rithish' not in text
assert '\ufffd' not in text
assert all(f'[{i}]' in text for i in range(1,21))
assert all(f'Page {i}' in p.extract_text() for i,p in enumerate(reader.pages,1))
assert pdf.read_bytes() == (render/'Review_Manuscript.pdf').read_bytes()
bad=[]
with pdfplumber.open(pdf) as d:
    for i,page in enumerate(d.pages,1):
        for w in page.extract_words():
            if w['x0']<15 or w['x1']>page.width-15 or w['top']<15 or w['bottom']>page.height-15:
                bad.append((i,w))
assert not bad,bad
imgs=sorted(render.glob('page-*.png'),key=lambda p:int(p.stem.split('-')[1]))
assert len(imgs)==len(reader.pages)
for start in range(0,len(imgs),4):
    sheet=Image.new('RGB',(1240,1640),'#dddddd'); draw=ImageDraw.Draw(sheet)
    for j,p in enumerate(imgs[start:start+4]):
        im=Image.open(p).convert('RGB'); im.thumbnail((600,780))
        x=(j%2)*620+(620-im.width)//2; y=(j//2)*820+22
        sheet.paste(im,(x,y));draw.text(((j%2)*620+15,(j//2)*820+5),f'Page {start+j+1}',fill='black')
    sheet.save(render/f'review-{start//4+1}.png')
report={'pages':len(reader.pages),'all_page_numbers_present':True,'all_reference_numbers_present':True,'sole_author_verified':True,'replacement_character_check':True,'out_of_bounds_words':bad,'pdf_matches_word_export':True}
(qa/'layout_checks.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
