"""Build the AIML-A02 engineering report from the bundled study outputs."""
from pathlib import Path
import csv
import json

from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parent
ART = ROOT / "artifacts"
cat = json.loads((ART / "report.json").read_text(encoding="utf-8"))["results"]
val = json.loads((ART / "validation.json").read_text(encoding="utf-8"))
meta = json.loads((ART / "study/manifest.json").read_text(encoding="utf-8"))
with (ART / "study/ablation.csv").open() as source:
    vote = next(r for r in csv.DictReader(source) if r['fold']=='holdout' and r['variant']=='Tuned vote')
    vote['recall'] = [vote[k] for k in ['normal','suspect','pathological']]

c=Canvas(str(ROOT/"Project-Report.pdf"), pagesize=(595,842), pageCompression=1)
c.setTitle("Fetal Health Risk Assessment | Final-year engineering project | AIML-A02")
c.setAuthor("AIML-A02")
ink,muted,navy,purple,teal,subtle,rose="#18243B","#50617B","#201B4C","#5342CB","#007763","#F3F4FB","#AC3454"
white="#FFFFFF"
def rect(x,y,w,h,tone,rad=0):
    c.setFillColor(HexColor(tone))
    c.roundRect(x,842-y-h,w,h,rad,fill=1,stroke=0)

def label(x,y,s,size=10,tone=ink,bold=False,right=False):
    font="Helvetica-Bold" if bold else "Helvetica"
    c.setFont(font,size)
    c.setFillColor(HexColor(tone))
    length=c.stringWidth(str(s),font,size)
    assert (x-length >= 0 if right else x+length<=595), s
    (c.drawRightString if right else c.drawString)(x,842-y,str(s))

def para(y,s,x=42,w=511,size=11,leading=16,tone=muted,bold=False):
    rows=simpleSplit(s,'Helvetica-Bold' if bold else 'Helvetica',size,w)
    for line in rows:
        label(x,y,line,size,tone,bold)
        y+=leading
    return y

def heading(n,category,title,lead):
    rect(0,0,595,6,purple)
    label(42,42,"FETAL HEALTH RISK ASSESSMENT    /    AIML-A02",10,purple,True)
    label(553,42,category.upper(),9,muted,True,True)
    label(42,92,title,24,navy,True)
    assert para(118,lead,size=11.5,leading=16)<=180
    rect(42,790,511,1,"#DCE0EC")
    label(42,812,"Research prototype   /   Public CTG examples and simulated data only",9,muted)
    label(553,812,f"{n:02d}    /    08",9,purple,True,True)
    c.bookmarkPage(str(n))
    c.addOutlineEntry(title,str(n))

def note(y,title,body,height=94):
    rect(42,y,511,height,"#EEECFF",9)
    label(57,y+23,title,11.5,purple,True)
    assert para(y+43,body,57,477,10.5,14,ink)<=y+height+4,title

def block(y,title,body):
    label(42,y,title,13,navy,True)
    return para(y+21,body)

def table(y,head,rows,xs,h=27):
    rect(42,y,511,27,navy,5)
    for i,(v,x) in enumerate(zip(head,xs)):
        label(x,y+17,v,9,white,True,i>0)
    for j,row in enumerate(rows):
        top=y+27+j*h
        if j%2==0:rect(42,top,511,h,subtle)
        for i,(v,x) in enumerate(zip(row,xs)):
            label(x,top+h*.65,v,10,ink if i else purple,not i,i>0)
    return y+27+len(rows)*h

# 1. Use the supplied module plan for the title and team credits.
rect(0,0,595,425,navy)
rect(42,47,84,24,purple,6)
label(52,63,"AIML-A02",11,white,True)
label(553,63,"FINAL-YEAR PROJECT     /     ENGINEERING REPORT",9,"#D8D6FF",True,True)
label(40,154,"Fetal Health Risk Assessment",36,white,True)
para(201,"An Optimized Explainable Ensemble Learning Framework for AI-Assisted Early Fetal Health Risk Assessment Using Cardiotocography Data",42,498,21,29,white,True)
label(42,342,"21 CTG inputs",15,white,True)
label(224,342,"3 class labels",15,white,True)
label(406,342,"2 app models",15,white,True)
for x,col in [(42,"#A89DFF"),(224,"#4BD6C3"),(406,"#FBBD8D")]:
    rect(x,358,145,4,col,2)
label(42,473,"RESEARCH QUESTION",10,purple,True)
para(510,"How well can a model distinguish three CTG segment labels, and how can a reviewer check the reasons behind each prediction?",42,506,17,22,ink,True)
para(607,"The study compares recording-grouped evaluations, model explanations and a review workflow for low-confidence predictions.")
note(653,"Scope of the submission","The system studies expert-assigned segment labels on public data. The application demonstrates model interpretation and review using simulated profiles. Clinical use requires evidence beyond this project.",102)
label(42,808,"Internal evaluation   /   Reproducible research demonstration",9,muted)
c.bookmarkPage("1")
c.addOutlineEntry("Fetal Health Risk Assessment", "1")
c.showPage()

# 2. Architecture.
heading(2,"Project overview","What the system does","Can a reviewer see how an ensemble reaches a classification, check which inputs influenced the score and find cases that merit a second look?")
block(186,"Abstract","Fetal Health Risk Assessment compares classification models on cardiotocography (CTG) summary features. It pairs a three-class prediction with signed feature contributions, an experimental index and a private review queue. A separate workspace manages access and reports aggregate activity.")
label(42,298,"From inputs to review",14,navy,True)
for j,(name,detail) in enumerate([
    ("React interface","A doctor enters 21 values or imports one CSV row for a simulated profile."),
    ("Flask API","The server checks the session, role, ownership, input ranges and histogram identity."),
    ("Model inference","CatBoost or the stacked model returns probabilities for Normal, Suspect and Pathological."),
    ("Explainability","Class SHAP explains the raw margin. Grouped permutation SHAP explains changes in the index. Stack also exposes a local LIME fit."),
    ("Review and export","SQLite stores saved inputs and review status. ReportLab generates two-page PDFs on demand. Admins see aggregate trends.")]):
    y=314+65*j
    rect(42,y,511,57,subtle,7)
    rect(54,y+13,30,30,purple if j<4 else teal,7)
    label(63,y+32,f"{j+1:02d}",11,white,True)
    label(99,y+19,name,11,navy,True)
    assert para(y+34,detail,99,442,9.5,12)<y+65
note(662,"Scope of the prediction","The target is an existing dataset label. The model receives numeric summaries without a raw waveform, longitudinal context or verified outcome. Its output cannot establish a diagnosis.",93)
c.showPage()

# 3. Data.
heading(3,"M0 - M2   /   Data","A recording-aware evaluation","A recording may contain related segments. Keeping complete recording files in a single partition reduces the chance of evaluating on near-duplicates from training.")
label(42,181,"Raw UCI class distribution",14,navy,True)
for j,(name,n,color) in enumerate([("Normal",1655,teal),("Suspect",295,"#A96200"),("Pathological",176,rose)]):
    y=203+32*j
    label(42,y+10,name,10.5,ink,True)
    rect(140,y,310,11,subtle,4)
    rect(140,y,310*n/2126,11,color,4)
    label(553,y+10,f"{n:,}   /   {n/2126:.1%}",10,muted,True,True)
block(334,"Cleaning and feature checks","The archive contains 2,126 segments. Rounding to eight decimal places, collapsing identical labeled vectors and removing ambiguous vectors leaves 2,110 segments in 352 recordings. There are no missing predictor values. Outlier flags are retained for inspection.")
parts=meta['partitions']
table(430,["Partition","Files","Normal","Suspect","Pathological","Rows"],
      [[k.title(),v["files"],*v["classes"],v["rows"]] for k,v in parts.items()],[53,208,280,358,470,540])
block(553,"Preventing leakage","Within each development split, the training fold alone determines scaling, feature selection, weights and synthetic samples. Ten preprocessing configurations compare standard and robust scaling, resampling, class weights and feature selection.")
note(662,"Limits of the split","The archive lacks a patient identifier. Recording separation cannot guarantee separation by person. The team inspected this holdout during development, so the results describe internal performance.",97)
c.showPage()

# 4. Holdout comparisons.
heading(4,"M3 - M6   /   Model selection","Where the ensemble helped","The weighted vote led grouped development macro-F1. On the previously inspected holdout, a random forest trained with SMOTE scored higher than either model exposed in the app.")
rows=[]
for name,r in [('Logistic regression',cat['Logistic regression']),('SVM',cat['SVM']),('Random forest',cat['Random forest']),('Forest + SMOTE',cat['Forest + SMOTE']),('XGBoost',val['results']['XGBoost']),('LightGBM',val['results']['LightGBM']),('Tuned vote',vote),('CatBoost v1',cat['CatBoost']),('Stack v2',val['results']['Stack'])]:
    rows.append([name,*[f"{float(x):.2%}" for x in [r['accuracy'],r['balanced'],r['macro'],r['recall'][2]]]])
table(174,["Model","Accuracy","Balanced","Macro-F1","Path. recall"],rows,[53,266,355,442,541],25)
para(450,"Balanced is the mean of the three recalls. Path. recall uses the 57 Pathological examples.",size=9.5)
block(494,"Why keep stacking in the demo?","Stack v2 combines nine out-of-fold margins from XGBoost, LightGBM and CatBoost with logistic regression. It demonstrates how two models can disagree even on identical inputs. The app retains CatBoost as its default and exposes Stack for comparison.")
block(600,"Statistical interpretation","Stack trailed forest with SMOTE by 4.16 macro-F1 points. The 95% recording bootstrap interval was -8.97 to -0.43 points. McNemar by segment (p = 0.115) and Wilcoxon by recording (p = 0.128) assess correctness differences, a different statistic.")
note(684,"Reproduction boundary","The paper comparison uses a separate row split. Its exact partitions are unavailable. Keep that exercise separate from all grouped model selection and holdout comparisons.",78)
c.showPage()


# 5. Confusion matrices and calibration.
heading(5,"M5 - M6   /   Validation","The errors behind the averages","Both app models correctly labeled 54 of 57 Pathological examples. Their handling of Suspect examples differed considerably.")
for start,name,r in [(42,"CatBoost v1",cat['CatBoost']),(305,"Stack v2",val['results']['Stack'])]:
    label(start,190,name,14,navy,True)
    for i,short in enumerate(["N","S","P"]):
        label(start+95+i*52,220,short,10,muted,True)
        label(start,253+i*42,["Normal","Suspect","Pathological"][i],9,ink,True)
        for j,n in enumerate(r["matrix"][i]):
            x=start+78+j*52
            y=231+i*42
            rect(x,y,47,36,"#DDF3EB" if i==j else "#FFE8ED" if n>0 else subtle,5)
            label(x+31,y+23,n,12,teal if i==j else rose if n else muted,True,True)
para(383,"Rows give dataset labels. Columns give predictions in Normal, Suspect, Pathological order.",size=10)
block(431,"Which mistakes matter to the research question?","CatBoost recognized 40 of 60 Suspect examples. The stack recognized 32. Of the 28 remaining Suspect examples, the stack assigned every one to Normal. The large Normal class makes this weakness easy to miss when reporting accuracy alone.")
block(547,"Calibration and the cost of a lower cutoff","The separate vote experiment used nested recording folds and 40 tuning trials per search. Its raw Brier score was 0.104. Neither sigmoid nor isotonic calibration improved that score. A 0.15 Pathological cutoff found 56 of 57 cases but increased false positives from zero to eight.")
note(666,"What stayed in the application","The threshold experiment remained separate from the app. The app labels each case using the largest class probability. Its low-confidence flag uses a separate 0.75 cutoff.",92)
c.showPage()

# 6. Interpretation.
heading(6,"M7 - M8   /   Explainability","What moved the index?","The prediction, model confidence and experimental index answer three different questions. This example shows where they can diverge.")
label(42,182,"Case CTG-0021   /   CatBoost v1",14,navy,True)
for j,(title,number) in enumerate([("Predicted class","Pathological"),("Confidence","79.3%"),("Experimental index","86.0 / 100")]):
    x=42+173*j
    rect(x,202,164,65,subtle,8)
    label(x+12,223,title,9,muted)
    label(x+12,249,number,15,purple,True)
para(296,"Index = 50 x P(Suspect) + 100 x P(Pathological). The unrounded score sets the band. Low is below 25, Intermediate is 25 to below 75 and High starts at 75.")
table(351,["Selected SHAP effects","Case input","Reference median","Index points"],
      [["Prolonged heart rate drops","0.003356/s","0/s","+38.3"],["Histogram mean","104","136","+14.4"],["Abnormal short-term variability","30%","49%","-7.2"]],[53,306,438,542],26)
para(482,"The model starts from a mean index of 15.7 over 1,636 development rows. All 19 grouped contributions add approximately 70.3 points. The three rows above show only selected effects.",size=10.5)
block(557,"Why use two forms of SHAP?","Tree contributions explain the predicted class score before conversion to probabilities. Grouped permutation SHAP instead averages changes to the index over paired forward and reverse paths. The histogram endpoints and width move together to preserve their identity.")
note(668,"A useful counterexample for the viva","For CTG-0598, both models predict Suspect despite a Pathological reference. CatBoost confidence is 76.1%, just above the review cutoff. A plausible explanation and agreement can accompany an error.",95)
c.showPage()

# 7. Engineering.
heading(7,"M9 - M10   /   Verification","How the prototype was checked","Local deployment separates the doctor and administrator roles. The test suite uses temporary workspaces and synthetic accounts.")
for j,(name,detail) in enumerate([
    ("Doctor workspace","Each doctor owns their simulated profiles and saved assessments. Input checks cover length, numeric ranges, integer fields and the histogram width. The comparison view uses the same inputs for both models."),
    ("A review is tied to a version","The review desk prioritizes lower confidence. A review applies to one saved revision, model version and rules version. A later edit clears the review. A stale request cannot acknowledge the new inputs."),
    ("Administrator workspace","Admins manage accounts and access events. Trend exports contain monthly counts of saves. Survey scoring processes anonymous CSV responses in the browser and exports aggregate statistics."),
    ("Verification evidence","The suite includes 30 backend checks, including access boundaries, migrations, score reconstruction and stale reviews. Browser tests cover role separation, the review queue, both languages, exports and layout."),
    ("Remaining evidence","No independent clinical cohort, signed expert assessment or genuine usability responses were supplied. The blank worksheet and synthetic scoring tests cannot establish usability or clinical validity.")]):
    y=181+j*104
    label(42,y,f"{j+1:02d}",13,purple,True)
    label(80,y,name,13,navy,True)
    assert para(y+21,detail,80,470,10.7,15)<y+102
note(693,"Deployment","Run docker compose up -d --build --wait and open http://127.0.0.1:5080 on the host. Keep simulated records and credentials outside the submission archive.",74)
c.showPage()

# 8. Demonstration, limitations and evidence links.
heading(8,"Presentation   /   Evidence","A five-minute demonstration","Use the same public examples for each rehearsal. Prepare the two sample PDFs as an offline backup and sign in before the session.")
for j,(time,title,detail) in enumerate([
 ("0:00","Frame the task","Introduce the three segment labels, 21 inputs and recording-separated evaluation. Explain why class imbalance makes macro-F1 useful."),
 ("0:45","Show an explanation","Open CTG-0021 in the review desk. Select Overview, switch languages and show how the largest index effects differ from raw class SHAP."),
 ("1:50","Demonstrate a failure","Compare the same inputs for CTG-0598. Both predictions miss the reference. Explain why independent review remains necessary."),
 ("2:45","Complete the workflow","Use CTG-0598 as a template. Save a simulated assessment with Stack selected. Find it under Low confidence. Inspect the PDF, mark it reviewed and reopen it."),
 ("4:00","Close with evidence","Show Model results. Compare holdout macro-F1 against forest with SMOTE. Explain the difference between prototype tests and external validation.")]):
    y=177+j*81
    rect(42,y-14,49,23,"#EAE8FF",5)
    label(52,y+1,time,10,purple,True)
    label(105,y,title,12,navy,True)
    assert para(y+18,detail,105,446,10.3,14)<y+80
label(42,599,"Sources and supporting files",13,navy,True)
for j,(caption,url) in enumerate([
    ("UCI Cardiotocography dataset  /  DOI 10.24432/C51S4N","https://doi.org/10.24432/C51S4N"),
    ("Nazli et al.  /  Diagnostics 2025, 15(10), 1250  /  Base paper","https://www.mdpi.com/2075-4418/15/10/1250"),
    ("SHAP documentation  /  Permutation explainer","https://shap.readthedocs.io/en/latest/generated/shap.PermutationExplainer.html")]):
    y=626+21*j
    label(42,y,caption,10,purple,True)
    c.linkURL(url,(42,842-y-3,500,842-y+11),relative=0)
para(701,"See MODULES.md, MATH.md, TRIPOD.md, REVIEW.md, TESTING.md, artifacts/report.json, artifacts/validation.json and artifacts/study/manifest.json.",size=10)
para(751,"This report records implementation and internal tests. Institutional declarations and reviewer signatures remain with the team.",size=9.5,leading=13)
c.showPage()
c.save()


