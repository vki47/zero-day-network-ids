"""Prepare a journal-neutral reviewer manuscript without altering experiment outputs."""
from pathlib import Path
import re, json, shutil, csv, gzip, math, collections, hashlib
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'paper/Publication_Review_Ready'
QA = ROOT / 'qa/publication_ready_20261009'
OUT.mkdir(exist_ok=True)
QA.mkdir(exist_ok=True)
source = ROOT / 'paper/Final_Draft.docx'
doc = Document(source)
old_author = 'Vignesh Suresh and Rithish Kumaran J'
EDITORIAL = {
    'Isolation Forest identifies unusual feature vectors [1].': 'Isolation Forest (IF) identifies unusual feature vectors [1].',
    'A reconstruction autoencoder learns patterns in benign traffic': 'A reconstruction autoencoder (AE) learns patterns in benign traffic',
    'Model selection maximizes known-attack development AP.': 'Model selection maximizes known-attack development average precision (AP).',
    'measure actual test FPR.': 'measure the actual test false-positive rate (FPR).',
    'Table 4 includes the sparse families so that': 'In Table 4, IF denotes Isolation Forest, AE denotes the deep autoencoder and E-SAGE denotes E-GraphSAGE; parentheses report seed standard deviations. The table includes the sparse families so that',
}
for p in doc.paragraphs:
    if p.text == old_author:
        p.text = 'Vignesh Suresh'
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if p.text.startswith('Responsibility for'):
        pass
    for r in p.runs:
        if 'named human authors' in r.text:
            r.text = r.text.replace('named human authors', 'named human author')
    if p.text == 'The dataset supplied by the authors matches that hash.':
        p.text = p.text.replace('authors', 'author')
    for r in p.runs:
        if 'dataset supplied by the authors' in r.text:
            r.text = r.text.replace('dataset supplied by the authors', 'dataset supplied by the author')
        for before, after in EDITORIAL.items():
            if before in r.text:
                r.text = r.text.replace(before, after)

for name in ['Normal', 'Title', 'Subtitle', 'Heading 1', 'Heading 2', 'Caption']:
    style = doc.styles[name]
    style.font.name = 'Times New Roman'
    style.font.color.rgb = RGBColor(0, 0, 0)
normal = doc.styles['Normal']
normal.font.size = Pt(12)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.widow_control = True
doc.styles['Title'].font.size = Pt(18)
doc.styles['Subtitle'].font.size = Pt(12)
for name in ['Heading 1', 'Heading 2']:
    st = doc.styles[name]
    st.font.size = Pt(13 if name == 'Heading 1' else 12)
    st.font.bold = True
    st.paragraph_format.line_spacing = 1.0
    st.paragraph_format.space_before = Pt(12)
    st.paragraph_format.space_after = Pt(6)
    st.paragraph_format.keep_with_next = True
doc.styles['Caption'].font.size = Pt(10)
doc.styles['Caption'].paragraph_format.line_spacing = 1.0

in_refs = False
for p in doc.paragraphs:
    pf = p.paragraph_format
    if p.text == 'References':
        in_refs = True
    if p.style.name == 'Normal':
        pf.line_spacing = 1.5
        pf.space_after = Pt(6)
        for r in p.runs:
            r.font.size = Pt(12)
    if in_refs and re.match(r'^\[\d+\]', p.text):
        pf.line_spacing = 1.0
        pf.space_after = Pt(7)
        pf.keep_together = True
        pf.left_indent = Inches(.3)
        pf.first_line_indent = Inches(-.3)
        for r in p.runs:
            r.font.size = Pt(10.5)
    if p.style.name in ['Title', 'Subtitle']:
        pf.line_spacing = 1.0
    if p.style.name == 'Caption':
        pf.line_spacing = 1.0
        pf.keep_together = True
        for r in p.runs:
            r.font.size = Pt(10)
        # Table captions precede the object; figure captions follow it.
        pf.keep_with_next = p.text.startswith('Table ')
    if p._p.xpath('.//w:drawing'):
        pf.keep_with_next = True
        pf.line_spacing = 1.0
        pf.space_after = Pt(3)
    if p._p.xpath('.//m:oMath'):
        pf.line_spacing = 1.0
        pf.space_before = Pt(6)
        pf.space_after = Pt(6)
        pf.keep_together = True

for table in doc.tables:
    # Keep a numeric table together and repeat its header if a renderer splits it.
    for i, row in enumerate(table.rows):
        pr = row._tr.get_or_add_trPr()
        if pr.find(qn('w:cantSplit')) is None:
            pr.append(OxmlElement('w:cantSplit'))
        if i == 0:
            repeat = OxmlElement('w:tblHeader'); pr.append(repeat)
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.space_before = Pt(3)
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.keep_with_next = i < len(table.rows)-1
                for r in p.runs:
                    r.font.name = 'Times New Roman'
                    r.font.size = Pt(10)
                    r.font.color.rgb = RGBColor(0,0,0)

for section in doc.sections:
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    # Retain the existing text width so all source figures and tables fit.
    section.top_margin = Inches(.85)
    section.bottom_margin = Inches(.85)
    section.header_distance = Inches(.3)
    section.footer_distance = Inches(.35)
    for x in section._sectPr.findall(qn('w:lnNumType')):
        section._sectPr.remove(x)
    lines = OxmlElement('w:lnNumType')
    lines.set(qn('w:countBy'), '5')
    lines.set(qn('w:restart'), 'continuous')
    lines.set(qn('w:distance'), '160')
    section._sectPr.append(lines)
    footer = section.footer.paragraphs[0]
    footer.clear()
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = footer.add_run('Page '); r.font.size = Pt(9)
    fld = OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), 'PAGE')
    footer._p.append(fld)

doc.core_properties.author = 'Vignesh Suresh'
doc.core_properties.last_modified_by = 'Vignesh Suresh'
doc.core_properties.title = doc.paragraphs[0].text
doc.core_properties.subject = 'Unseen attack detection, calibration transfer and graph topology'
doc.core_properties.comments = ''
doc.save(OUT / 'Review_Manuscript.docx')
md = (ROOT/'paper/Final_Draft.md').read_text(encoding='utf-8')
md = md.replace(old_author, 'Vignesh Suresh').replace('named human authors', 'named human author').replace('dataset supplied by the authors', 'dataset supplied by the author')
for before, after in EDITORIAL.items():
    md = md.replace(before, after)
md = md.replace('../figures/', 'figures/')
(OUT/'Review_Manuscript.md').write_text(md, encoding='utf-8')
shutil.copy2(ROOT/'references/references.bib', OUT/'references.bib')
(OUT/'figures').mkdir(exist_ok=True)
for stem in ['family_recall', 'calibration_transfer', 'precision_recall', 'training_cost']:
    for suffix in ['.png','.pdf']:
        shutil.copy2(ROOT/'figures'/f'{stem}{suffix}', OUT/'figures'/f'{stem}{suffix}')
(OUT/'Supplementary_Results').mkdir(exist_ok=True)
for name in ['metrics.csv','summary.csv','macro_supported_families.csv','window_bootstrap_intervals.csv','paired_topology_deltas.csv','unseen_vs_benign_ap.csv','costs.csv']:
    shutil.copy2(ROOT/'results'/name, OUT/'Supplementary_Results'/name)
for name in ['EXPERIMENT_PROTOCOL.md','DATA_CARD.md']:
    shutil.copy2(ROOT/'docs'/name, OUT/'Supplementary_Results'/name)
(OUT/'AUTHOR_DETAILS.json').write_text(json.dumps({'author':'Vignesh Suresh','affiliation':None,'corresponding_email':None,'ORCID':None,'journal':None,'funding_statement':None,'competing_interests_statement':None,'contribution_statement':None},indent=2),encoding='utf-8')
(OUT/'Submission_Checklist.md').write_text('''# Submission checklist

Prepared 9 October 2026 for sole author Vignesh Suresh.

The manuscript is formatted for journal-neutral review: a single column, Times New Roman, 12-point body text, 1.5 line spacing, numbered sections, page numbers, line numbers at five-line intervals, editable equations, eight tables, four figures and 20 numbered references. The PDF is exported from the reviewed Word file. Figures are supplied as PNG and vector PDF, and the bibliography is supplied as BibTeX. Numeric table content and experimental outputs were preserved.

## Author actions before submission

- Select a journal and apply its current article template, page or word limit, reference style, figure requirements and review anonymity policy.
- Supply the affiliation, corresponding-author email and ORCID if required. Use a separate title page if the journal requests one.
- Confirm authorship and scientific interpretation. The author list in this folder contains only Vignesh Suresh, as instructed.
- Supply accurate funding, competing-interest and contribution statements. Missing details have not been turned into invented declarations.
- Determine whether an ethics or data-use statement is required and provide the applicable information.
- Provide a reviewer-accessible code and results archive or repository address. The full local reproducibility package remains at Final_Research; this folder contains a compact selection of supporting results rather than all checkpoints and per-flow predictions.
- Retain the source dataset provenance and stated reuse restrictions when depositing materials.
- Check the chosen journal's AI-assistance policy against the disclosure already in the manuscript.
- Confirm original submission, prior publication, copyright and exclusivity statements before signing a cover letter or submission form.

## Evidence and scope

This is an empirical comparison on one retained dataset sample and one partition design. It is not evidence of discovering new vulnerabilities. The primary test uses grouped random earlier windows; later windows provide an internal temporal stress evaluation. The paper explicitly reports sparse family support, shared test observations, unequal supervision, offline full-window graph inference, degree-preserving rewiring and deteriorating graph false-alarm rates. Additional independent captures would require further experiments.

No publication submission, public upload, external similarity-service scan or author attestation has been performed. Venue eligibility and acceptance remain editorial decisions. This package is ready for author and publication review; the items above must be completed for a particular journal's submission.
''',encoding='utf-8')
(OUT/'README.md').write_text('''# Publication review package

Sole author: Vignesh Suresh. Prepared 9 October 2026.

- Review_Manuscript.docx is the editable, journal-neutral review manuscript.
- Review_Manuscript.pdf is the matching reviewed export with page and line numbers.
- Review_Manuscript.md is the text source with relative links to included figures.
- references.bib provides the 20-entry bibliography.
- figures contains the four manuscript figures in PNG and vector PDF.
- Supplementary_Results contains detailed metrics, family summaries, bootstrap intervals, topology comparisons, computational costs and experimental documentation.
- Submission_Checklist.md records the details needed before submission to a selected journal.
- AUTHOR_DETAILS.json records the confirmed author name and the remaining author-supplied fields.
- Review_Report.md records the checks completed for this package.

The full reproducibility package, including source code, saved models and per-flow scores, remains in C:/Projects/zero-day-network-ids/Final_Research. The original manuscript was preserved. No journal has been selected and no submission has been made.
''',encoding='utf-8')

# Structural preservation checks on the actual editable artifact.
new = Document(OUT/'Review_Manuscript.docx')
assert [[c.text for c in row.cells] for t in doc.tables for row in t.rows] == [[c.text for c in row.cells] for t in new.tables for row in t.rows]
assert len(new.tables) == 8 and len(new.inline_shapes) == 4
assert 'Rithish' not in '\n'.join(p.text for p in new.paragraphs)
body = md.split('## References')[0]
cites = {int(n) for group in re.findall(r'\[([\d,]+)\]',body) for n in group.split(',')}
assert cites == set(range(1,21))
assert len(re.findall(r'^@', (OUT/'references.bib').read_text(),re.M)) == 20
original = Document(source)
assert len(new._element.xpath('.//m:oMath')) == len(original._element.xpath('.//m:oMath'))
print(json.dumps({'output':str(OUT),'tables':len(new.tables),'figures':len(new.inline_shapes),'references':len(cites),'native_equations':len(new._element.xpath('.//m:oMath'))}))
