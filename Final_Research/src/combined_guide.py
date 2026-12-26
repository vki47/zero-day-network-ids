"""Generate the companion teaching booklet from the checked combined study."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from combined_fetch import ROOT
import csv
dest=ROOT/'paper/Combined'
out=ROOT/'results/combined'
cv=Canvas(str(dest/'Defense_Guide.pdf'),pagesize=(612,792))
cv.setTitle('Defending the NetFlow study | A five-page guide')
ink='#132D45';teal='#00685F';grey='#405768';rust='#A03C1B'
def rect(x,y,w,h,color):
    cv.setFillColor(HexColor(color));cv.rect(x,y,w,h,fill=1,stroke=0)
def text(x,y,s,size=11,color=ink,font='Helvetica',align='left'):
    cv.setFillColor(HexColor(color));cv.setFont(font,size)
    fn={'left':cv.drawString,'right':cv.drawRightString,'center':cv.drawCentredString}[align]
    fn(x,y,s)
def para(s,size=12,leading=16.6,gap=12,x=45,w=522,color=ink):
    global y
    p=Paragraph(s,ParagraphStyle('p',fontName='Helvetica',fontSize=size,leading=leading,textColor=HexColor(color)))
    h=p.wrap(w,800)[1]
    y-=h
    p.drawOn(cv,x,y);y-=gap
def head(s):
    global y
    y-=16
    text(45,y,s,15,teal,'Helvetica-Bold')
    y-=8
def start(num,section,title):
    global y
    rect(0,784,612,8,teal)
    text(45,748,'NETFLOW    /    ORAL DEFENSE',10,teal,'Helvetica-Bold')
    text(567,748,section.upper(),10,grey,'Helvetica-Bold','right')
    text(45,702,title,25,ink,'Helvetica-Bold')
    rect(45,50,522,1,'#C3D4D7')
    text(45,30,'UNSEEN NETWORK INTRUSIONS     /     STUDY GUIDE',9,grey,'Helvetica-Bold')
    text(567,30,f'{num}   /   5',10,teal,'Helvetica-Bold','right')
    y=677
def end():
    print('bottom',y)
    assert y>=48
    cv.showPage()
def panel(s):
    global y
    p=Paragraph(s,ParagraphStyle('quote',fontName='Helvetica',fontSize=12.5,leading=17.5,textColor=HexColor(ink)))
    h=p.wrap(492,800)[1]
    rect(45,y-h-24,522,h+24,'#E4F2EF');rect(45,y-h-24,4,h+24,teal)
    p.drawOn(cv,60,y-h-12);y-=h+40
def table(rows,widths,h=28):
    global y
    for i,row in enumerate(rows):
        y-=h
        rect(45,y,522,h,ink if i==0 else ('#EAF2F5' if i%2 else '#F6F8F9'))
        x=45
        for j,(item,w) in enumerate(zip(row,widths)):
            text(x+9 if j==0 else x+w-9,y+h/2-4,item,10.7,'#FFFFFF' if not i else ink,'Helvetica-Bold' if i==0 or j==0 else 'Helvetica','left' if j==0 else 'right')
            x+=w
    y-=16
def qa(q,a):
    global y
    y-=14;text(45,y,q,12.3,teal,'Helvetica-Bold');y-=6
    para(a,11.5,15.2,11)
start(1,'Start here','What did we actually test?')
panel('<b>One sentence to remember</b><br/>We tested whether three detectors could catch an attack category hidden during training, then checked whether their alarm rules still worked when the traffic changed.')
head('Imagine hiding one chapter of a textbook')
para('Suppose you study examples of several kinds of attacks but never see the chapter on reconnaissance. In the exam, can you spot reconnaissance traffic as suspicious? We hid one attack family at a time and repeated the test. The model only had to raise an alarm. It did not have to name the family.')
head('What did the models see?')
para('A <b>packet</b> is a small unit of network data. A <b>flow</b> summarizes related packets, like a call log showing who called, how long the call lasted and how much data moved. We studied flow records. The dataset supplies an answer key saying which were attacks.')
head('Your one-minute explanation')
para('“We compared E-GraphSAGE, a deep autoencoder and Isolation Forest. We used 93,703 network flows from UNSW and hid attack families during training. Two models caught every held-out attack in the four families with enough examples. That looked impressive, so we tried a simple rule using a packet field called TTL. It worked just as well on that test.”')
para('“We removed the TTL fields and retrained. The graph model still caught every supported attack. Then we tested the original models on three other traffic captures without changing their alarm cutoffs. The graph missed every BoT-IoT attack, and the autoencoder flagged everything across all three captures. Our main finding is that a good score on unseen families alone cannot tell us whether a detector will work on another network.”')
para('<b>Important boundary</b> &nbsp; Our use of “unseen” means a hidden dataset category. We did not discover a new software vulnerability or prove real-world zero-day protection.',11.4,15,color=rust)
end()
start(2,'Methods','Three ways to spot an attack')
head('1    E-GraphSAGE looks at who talks to whom')
para('Imagine drawing a dot for every device and an arrow for every flow during a minute. The model combines information from nearby arrows and devices, then scores each connection. It learns from normal traffic and labeled examples of other attacks. It waits for a completed minute, so this experiment is offline.')
head('2    A deep autoencoder tries to rebuild normal traffic')
para('It learns to squeeze a normal flow into a small set of numbers and reconstruct it. A large reconstruction error raises suspicion. A completely normal flow from another network can also look unfamiliar, which can cause a false alarm.')
head('3    Isolation Forest looks for unusual flows')
para('Imagine repeatedly dividing records with random questions about their features. A record that is easy to separate from the rest gets a high anomaly score. This model and the autoencoder learn from normal traffic only. An attack can still look ordinary to them.')
head('How we kept the exam separate from the lessons')
table([['Purpose','Minutes','Flows','What we used it for'],['Training','33','44,820','Learn patterns'],['Development','9','9,716','Choose model settings'],['Calibration','9','10,142','Set the alarm cutoff'],['Primary test','10','10,905','Test hidden families'],['Later test','16','18,120','Check changes over time']],[140,78,87,217],25)
para('Counts precede family removal. We kept whole minutes together and removed exact repeated model inputs across partitions. The models used 47 raw fields converted into 117 numbers. IP addresses connected the graph, but were excluded from the input columns.',11.5,15.5)
para('<b>Seed</b> means a starting number for randomness. We used 7, 19 and 43 to see whether a different random start changed the result. These are three runs on the same data.',11.5,15.5)
end()
start(3,'The shortcut test','Why did we investigate TTL?')
para('<b>TTL means Time To Live.</b> An IPv4 packet carries a number that limits how far it can travel. Each router reduces it by at least one. If it reaches zero, the router discards the packet. This stops packets from circulating forever.')
for i,(name,val) in enumerate([('Sender',64),('Router 1',63),('Router 2',62),('Router 3',61)]):
    x=45+135*i
    rect(x,y-62,117,62,'#E4F2EF')
    text(x+58,y-20,name,11,teal,'Helvetica-Bold','center')
    text(x+58,y-48,str(val),21,ink,'Helvetica-Bold','center')
    if i<3:text(x+126,y-36,'>',13,teal,'Helvetica-Bold','center')
y-=80
para('This example starts at 64. Other devices may start at a different value or travel a different route. <b>MIN_TTL</b> is the smallest packet TTL in a flow. <b>MAX_TTL</b> is the largest.')
head('A surprising result from the primary test')
table([['Observed minimum TTL','Normal flows','Attack flows'],['61 or less','10,543','0'],['Above 61','0','362']],[238,142,142])
para('A one-question decision tree learned the split in training. We chose the field using development data. The test showed a perfect separation. This is like identifying sports teams by the background in their photos. It might work on these photos and fail in another stadium. <b>Never treat 61 as a universal attack rule.</b>')
head('What happened when we removed both fields?')
table([['Held-out attack recall','With packet TTL','Without packet TTL'],['E-GraphSAGE','100.00%','100.00%'],['Deep autoencoder','100.00%','94.59%'],['Isolation Forest','2.14%','2.35%']],[195,148,179],25)
para('<b>How to defend the result</b> &nbsp; TTL alone was enough here. The retrained graph could also succeed without it. We cannot tell from this test whether the original graph used TTL, or which other fields replaced it.',11.6,15.5)
end()
start(4,'The results','How can 100% recall be a failure?')
panel('Imagine 100 attacks and 1,000 ordinary flows. A detector that flags everything catches all 100 attacks. Its <b>recall is 100%</b>. It also flags all 1,000 ordinary flows, so its <b>false-positive rate is 100%</b>. Only 100 of its 1,100 alarms are correct. That is <b>9.1% precision</b>.')
head('Read each pair as recall / false-positive rate')
q=list(csv.DictReader((out/'external_means.csv').open()))
r=[['Test','E-GraphSAGE','Autoencoder','Isolation Forest'],['UNSW primary','100 / 0.14','100 / 2.77','2.14 / 1.01'],['UNSW later','100 / 11.04','100 / 1.10','1.25 / 0.90']]
for label,d in zip(['BoT-IoT','ToN-IoT','CIC-2018'],dict.fromkeys(row['dataset'] for row in q)):
    z=[v for v in q if v['dataset']==d and v['block']=='pooled']
    assert [v['model'] for v in z]==['EGraphSAGE','Autoencoder','IsolationForest']
    r.append([label]+[f"{100*float(v['recall']):.2f} / {100*float(v['fpr']):.2f}".replace('100.00','100') for v in z])
table(r,[122,137,124,139],25)
para('All values are percentages. High first number, low second number is best. UNSW recall averages four held-out families equally. The three external rows cover <b>all</b> attacks on each new capture with the original settings. These are different questions.',11.5,15.3)
head('The cutoff is the line that triggers the alarm')
para('We set that line on normal UNSW traffic, aiming to flag about 1% of it. We kept the line fixed for other captures. For example, the seed-7 autoencoder cutoff was 0.0515. Even its lowest BoT-IoT score was 0.3124, so every flow raised an alarm.')
head('A score can be useful even if the cutoff fails')
para('Imagine a normal flow scores 3 and an attack scores 4. A cutoff of 1 flags both, but the attack still ranks higher. <b>AUROC</b> measures this ordering across attack–normal pairs. The autoencoder ranked about 83% of pairs correctly on BoT-IoT and only 19% on ToN-IoT, counting ties as half. Moving the cutoff cannot change the order.',11.6,15.6)
end()
start(5,'Viva practice','Questions to rehearse out loud')
qa('Why did you choose these three algorithms?', 'They represent three ways of finding suspicious traffic. E-GraphSAGE uses relationships and known attack labels. The autoencoder learns reconstruction, and Isolation Forest uses random partitions. Their training information differs, so the comparison cannot isolate architecture alone.')
qa('Which algorithm won?', 'E-GraphSAGE had the best combination of recall and false alarms among the original three on the primary test. No detector worked consistently across all the external captures at the original cutoff.')
qa('Why are there 362 attacks but only 346 in the main result?', 'Exploits (97), Fuzzers (174), Generic (33) and Reconnaissance (42) each had at least 20 examples. They total 346. The other 16 belonged to sparse families. We gave each supported family equal weight so the biggest one could not dominate.')
qa('Why not just deploy the TTL rule?', 'The cutoff may reflect device settings or routes in one lab. We did not establish a universal link to malicious behavior. A very simple rule matching our models is a reason to question how hard this benchmark is.')
qa('What did you contribute if TTL problems were already known?', 'We compared the same three methods under family exclusion, retraining without packet TTL and transfer with fixed alarm cutoffs. Measuring both alarm decisions and score ordering helped distinguish different failures.')
qa('What is the biggest weakness?', 'Each main family occurred in only three test minutes. Many flows may come from the same event. We also dropped long flows crossing a minute boundary and used one source training split. We need new sites and separate campaigns to test broader claims.')
qa('How do you know the results are correct?', 'The scripts checked counts and thresholds from saved scores. We resampled entire minutes to describe uncertainty. These are same-computer checks. Another researcher has yet to replicate them independently.')
qa('Where did AI help?', 'Codex helped write and run code, check results, search papers and draft text. Explain what you personally checked. Before presenting, work through the examples and repeat the calculations yourself.')
end()
cv.save()
