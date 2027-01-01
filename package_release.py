"""Assemble the public-data demonstration from an explicit allowlist, without live state."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import re
import csv

files = set(""".gitattributes README.md VIVA.md Project-Report.pdf project_report.py MODULES.md MATH.md TRIPOD.md REVIEW.md TESTING.md SUS-template.csv
CTG-primer.pdf Foundations.ipynb LogisticRegression.ipynb KNN.ipynb SVM.ipynb RandomForest.ipynb
.dockerignore .gitignore Dockerfile compose.yaml package.json package-lock.json tsconfig.json
runtime.txt requirements.txt study-requirements.txt rules.json data/CTG.xls
pathology.py train_pathology.py audit_pathology.py src/pathology.tsx src/pathology.css
artifacts/pathology.joblib artifacts/pathology.json artifacts/study/pathology-audit.json
access.py app.py dataset.py ensemble.py evaluate.py evidence.py explain.py learning.py plots.py primer.py prepare_media.py MEDIA.md
publish_study.py report_pdf.py rules.py study.py sus.py train.py package_release.py
browser_fixture.py smoke.py check_ui.py check_animation.py check_dashboards.py test_app.py test_study.py""".split())
for prefix,items in {
    'demo-inputs': 'CTG-0013.csv CTG-0021.csv CTG-0598.csv CTG-0698.csv',
    'src': 'reviewDesk.tsx reviewDesk.css usability.tsx admin.css admin.tsx assessment.tsx assets.d.ts auth.css auth.tsx common.tsx details.css features.ts main.tsx overview.tsx patients.tsx research.tsx style.css trends.css trends.tsx indexShap.tsx indexShap.css illustration.tsx illustration.css nursery.ts useScene.ts workspaceBanner.tsx workspaceBanner.css',
    'static': 'app.css app.js index.html inter-latin-wght-normal.woff2 Inter-LICENSE.txt mark.svg reliability.png swarm0.png swarm1.png swarm2.png experiments.png nursery.js nursery.webp maternity.webp doctor-scene.webp admin-scene.webp ultrasound.webp ultrasound.webm admin-scene.webm doctor-scene.webm maternity.webm nursery.webm Three-LICENSE.txt',
    'artifacts': 'cv.csv examples.csv experiments.json explanations.npz folds.csv model.cbm outliers.csv pearson.csv predictions.csv reference.csv report.json sample.pdf spearman.csv stack-report.pdf stack.joblib summary.csv trials.csv validation.json',
    'artifacts/study': 'ablation.csv baselines.csv cohorts.csv comparison.csv dictionary.csv Isotonic.csv Isotonic.joblib manifest.json paper.csv Platt.csv Platt.joblib preprocessing.csv Raw.csv review-cases.csv thresholds.csv training-pipeline.joblib validation.png weights-1.csv weights-2.csv weights-3.csv weights-holdout.csv'
}.items():
    files.update(prefix+'/'+item for item in items.split())

for f in files:
    path=Path(f)
    assert path.is_file() and not path.is_symlink(), f
    if path.suffix=='.md':
        for link in re.findall(r'\]\(([^)]+)\)',path.read_text(encoding='utf-8')):
            assert link.startswith('https://') or link in files,link
    if path.suffix=='.ipynb':
        for c in json.loads(path.read_text(encoding='utf-8'))['cells']:
            if c['cell_type']=='code':
                assert c['execution_count'] is not None and not any(v['output_type']=='error' for v in c['outputs'])
    if f.endswith('review-cases.csv'):
        rows=list(csv.DictReader(path.open(encoding='utf-8')))
        assert len(rows)==18 and all(not any(list(row.values())[-5:]) for row in rows)
    if f.endswith('SUS-template.csv'):
        assert len(path.read_text().splitlines())==1

with Path("artifacts/examples.csv").open() as source:
    rows = {int(r["source"]):r for r in csv.DictReader(source)}
for name in sorted(f for f in files if f.startswith("demo-inputs/")):
    with Path(name).open() as source:
        reader=csv.DictReader(source)
        row,=reader
        assert reader.fieldnames==list(rows[13])[:21]
        assert all(v==rows[int(Path(name).stem[4:])][k] for k,v in row.items())
archive='Fetal-Health-Risk-Assessment.zip'
with ZipFile(archive,'w',ZIP_DEFLATED) as package:
    for file in sorted(files):
        package.write(file,file)
with ZipFile(archive) as package:
    assert package.testzip() is None
    manifest=json.loads(package.read('artifacts/study/manifest.json'))
    for file,digest in manifest['sha256'].items():
        assert hashlib.sha256(package.read(file)).hexdigest()==digest,file
    print(f'Validated {len(files)} files and {len(manifest["sha256"])} checksums')


