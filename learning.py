"""Generate and execute the four individual practice notebooks from the project root."""

from pathlib import Path
import nbformat as nb
from nbclient import NotebookClient

lessons = {
    "LogisticRegression": (
        'LogisticRegression(max_iter=1500, class_weight="balanced")',
        "What changes when each class has equal total weight?",
    ),
    "KNN": (
        "KNeighborsClassifier(n_neighbors=7)",
        "How do scaling and the number of neighbours affect sensitivity to noise?",
    ),
    "SVM": (
        'SVC(C=1, class_weight="balanced")',
        "Compare a large margin with a tighter fit by changing C.",
    ),
    "RandomForest": (
        "RandomForestClassifier(n_estimators=100,random_state=42)",
        "What happens to the training gap when you limit tree depth?",
    ),
}
for stem, (model, challenge) in lessons.items():
    name = model.split("(")[0]
    book = nb.v4.new_notebook(
        cells=[
            nb.v4.new_markdown_cell(
                f"# {name}\nAIML-A02 | Practice notebook generated for individual review. The worked example uses only the development partition.\n\n**Investigation**  "
                + challenge
            ),
            nb.v4.new_code_cell("""from dataset import X,y,g,dev,folds
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score, confusion_matrix
import numpy as np
import pandas as pd
print(X.iloc[dev].shape, 'class frequencies', np.bincount(y[dev]))
X.iloc[dev].describe().T[['mean','std','min','max']]"""),
            nb.v4.new_markdown_cell(
                "## Validate on unseen recordings\nFit the scaler separately on each training fold. A validation segment must never share a recording with its training fold."
            ),
            nb.v4.new_code_cell(f"""rows=[]
oof=np.full(len(y),-1)
for a,b in folds:
    assert set(g[a]).isdisjoint(g[b])
    classifier=make_pipeline(StandardScaler(),{model})
    classifier.fit(X.iloc[a],y[a])
    oof[b]=classifier.predict(X.iloc[b])
    rows.append([f1_score(y[a],classifier.predict(X.iloc[a]),average='macro'),
                 f1_score(y[b],oof[b],average='macro')])
scores=pd.DataFrame(rows,columns=['train','validation'])
print(scores)
print('Mean and sample SD')
print(scores.agg(['mean','std']))"""),
            nb.v4.new_code_cell("""assert (oof[dev]>=0).all()
labels=['Normal','Suspect','Pathological']
print('Rows = reference labels. Columns = model predictions.')
pd.DataFrame(confusion_matrix(y[dev],oof[dev]),index=labels,columns=labels)"""),
            nb.v4.new_markdown_cell(
                "## Individual reflection\nA large training gap can indicate high variance. Weak performance on both partitions can suggest high bias. Inspect class errors and variation across folds before drawing a conclusion. Repeat the investigation above, record the change and explain which mistakes matter. Do not use the holdout to choose settings."
            ),
        ]
    )
    NotebookClient(book, timeout=180, kernel_name="python3").execute()
    nb.write(book, Path(f"{stem}.ipynb"))
    print(stem, flush=True)
