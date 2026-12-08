"""Refresh PDF page previews and contact sheets for manuscript visual review."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
from runtime_setup import configure_runtime
configure_runtime()
import fitz
from PIL import Image,ImageDraw

pdf=fitz.open(ROOT/'paper/Final_Draft.pdf')
dest=ROOT/'qa/pdf';dest.mkdir(parents=True,exist_ok=True)
for i,page in enumerate(pdf):
    page.get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(dest/f'page-{i+1}.png')
word=fitz.open(ROOT/'qa/docx_final/Final_Draft.pdf')
for doc in (pdf,word):
    text='\n'.join(p.get_text() for p in doc)
    assert 'Vignesh Suresh' in text and 'Rithish Kumaran J' in text
    assert '\ufffd' not in text
for directory,count in [(dest,len(pdf)),(ROOT/'qa/docx_final',len(word))]:
    for start in range(1,count+1,6):
        end=min(start+5,count)
        sheet=Image.new('RGB',(1200,1680),'#eeeeee');draw=ImageDraw.Draw(sheet)
        for j,index in enumerate(range(start,end+1)):
            im=Image.open(directory/f'page-{index}.png').convert('RGB')
            im.thumbnail((390,795))
            x=(j%3)*400+5;y=(j//3)*840+25
            sheet.paste(im,(x,y));draw.text((x,y-18),f'Page {index}',fill='black')
        sheet.save(directory/f'contact-{start}-{end}.png')
print(json.dumps({'pdf_pages':len(pdf),'word_pages':len(word),'authors_verified':True,'replacement_glyph_check':True}))
