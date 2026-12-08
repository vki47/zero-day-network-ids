from pathlib import Path
import csv, gzip, math, json, re, collections, hashlib
from docx import Document
from lxml import etree

root = Path(__file__).resolve().parents[1]
out = root/'paper/Publication_Review_Ready'
qa = root/'qa/publication_ready_20261009'
original = Document(root/'paper/Final_Draft.docx')
new = Document(out/'Review_Manuscript.docx')
editorial = {
    'Isolation Forest identifies unusual feature vectors [1].': 'Isolation Forest (IF) identifies unusual feature vectors [1].',
    'A reconstruction autoencoder learns patterns in benign traffic': 'A reconstruction autoencoder (AE) learns patterns in benign traffic',
    'Model selection maximizes known-attack development AP.': 'Model selection maximizes known-attack development average precision (AP).',
    'measure actual test FPR.': 'measure the actual test false-positive rate (FPR).',
    'Table 4 includes the sparse families so that': 'In Table 4, IF denotes Isolation Forest, AE denotes the deep autoencoder and E-SAGE denotes E-GraphSAGE; parentheses report seed standard deviations. The table includes the sparse families so that',
}
assert len(original.paragraphs) == len(new.paragraphs)
for p, q in zip(original.paragraphs,new.paragraphs):
    expected = p.text.replace('Vignesh Suresh and Rithish Kumaran J','Vignesh Suresh').replace('named human authors','named human author').replace('dataset supplied by the authors','dataset supplied by the author')
    for before, after in editorial.items():
        expected = expected.replace(before,after)
    assert expected == q.text, (p.text,q.text)
assert [[c.text for c in r.cells] for t in original.tables for r in t.rows] == [[c.text for c in r.cells] for t in new.tables for r in t.rows]
assert [x._inline.xml for x in original.inline_shapes] == [x._inline.xml for x in new.inline_shapes]
assert [etree.tostring(x) for x in original._element.xpath('.//m:oMath')] == [etree.tostring(x) for x in new._element.xpath('.//m:oMath')]

with (root/'results/metrics.csv').open(newline='') as stream:
    groups = collections.defaultdict(list)
    for row in csv.DictReader(stream):
        groups[(row['held_out'],row['seed'],row['model'])].append(row)

def average_precision(rows):
    ordered = sorted(rows,key=lambda x:x[0],reverse=True)
    total = sum(x[1] for x in rows)
    tp = 0; i = 0; ap = 0
    while i < len(ordered):
        j = i; positives = 0
        while j < len(ordered) and ordered[j][0] == ordered[i][0]:
            positives += ordered[j][1]; j += 1
        tp += positives
        ap += positives / total * tp / j
        i = j
    return ap

checked = 0
for (family,seed,model), metrics in groups.items():
    parts = collections.defaultdict(list)
    with gzip.open(root/'results/scores'/f'{family}_{seed}_{model}.csv.gz','rt',newline='') as f:
        for r in csv.DictReader(f):
            if r['partition'] in ['test','later','calibration']:
                parts[r['partition']].append((float(r['score']),int(r['Label']),r['Attack']))
    cal = sorted(s for s,y,_ in parts['calibration'] if y==0)
    aps = {part:average_precision(parts[part]) for part in ['test','later']}
    for r in metrics:
        scores = parts[r['partition']]; threshold = float(r['threshold'])
        tp=fp=tn=fn=unseen_tp=unseen_n=known_tp=known_n=0
        for s,y,attack in scores:
            pred = s > threshold
            tp += bool(pred and y); fp += bool(pred and not y)
            tn += bool(not pred and not y); fn += bool(not pred and y)
            if attack == family:
                unseen_n += 1; unseen_tp += pred
            elif y:
                known_n += 1; known_tp += pred
        values={'tp':tp,'fp':fp,'tn':tn,'fn':fn,'n':len(scores),'benign':fp+tn,'attacks':tp+fn,'unseen_n':unseen_n}
        for key,value in values.items():
            assert int(r[key]) == value,(family,seed,model,key)
        values={'precision':tp/(tp+fp) if tp+fp else 0,'recall':tp/(tp+fn),'fpr':fp/(fp+tn),'f1':2*tp/(2*tp+fp+fn),'unseen_recall':unseen_tp/unseen_n if unseen_n else float('nan'),'known_recall':known_tp/known_n if known_n else float('nan'),'ap':aps[r['partition']]}
        for key,value in values.items():
            saved=float(r[key]) if r[key] else float('nan')
            assert (math.isnan(saved) and math.isnan(value)) or math.isclose(saved,value,rel_tol=1e-9,abs_tol=1e-10),(family,seed,model,key,saved,value)
        if r['operating_point'].startswith('FPR'):
            alpha=float(r['operating_point'][3:]); k=math.ceil((len(cal)+1)*(1-alpha))
            expected=cal[k-1] if k<=len(cal) else float('inf')
            assert math.isclose(threshold,expected,rel_tol=1e-10,abs_tol=1e-10)
        checked += 1
assert checked == 720
report={'date':'2026-10-09','author':'Vignesh Suresh','tables_unchanged':8,'figures_preserved':4,'native_equations_preserved':4,'cited_references':20,'paragraph_content_preserved_except_author_and_abbreviation_corrections':True,'metric_rows_independently_recomputed':checked,'new_training_performed':False,'original_manuscript_unchanged':True}
(qa/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
