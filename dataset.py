import json
from pathlib import Path
import numpy as np
import pandas as pd
import optuna
from catboost import CatBoostClassifier, Pool
from scipy.special import softmax
from scipy.optimize import minimize_scalar
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, f1_score,
    recall_score, confusion_matrix, matthews_corrcoef, log_loss, roc_auc_score,
    precision_score)
from imblearn.pipeline import make_pipeline
from imblearn.over_sampling import SMOTE

out = Path('artifacts')
out.mkdir(exist_ok=True)
CTG_PATH = Path('data/CTG.xls')
# Rows 3–2128 contain the segments. Both sheets end with summary rows.
with pd.ExcelFile(CTG_PATH, engine='xlrd') as book:
    d = book.parse('Data', header=1, nrows=2126)
    raw = book.parse('Raw Data', header=0, skiprows=[1], nrows=2126)
assert d.NSP.isin([1, 2, 3]).all() and raw.FileName.notna().all()
assert (d[['b','e','NSP']].values == raw[['b','e','NSP']].values).all()
x = d.loc[:,'LB':'Tendency'].rename(columns=lambda c:c.split('.')[0]).round(8)
assert x.shape == (2126,21) and x.notna().all().all()
# Retain one copy only for unambiguous duplicate feature vectors.
unique = x.assign(label=d.NSP).drop_duplicates()
idx = unique.index[~unique.duplicated(list(x),keep=False)]
X,y,g = x.loc[idx].reset_index(drop=True),d.NSP.loc[idx].to_numpy(int)-1,raw.FileName.loc[idx].to_numpy()
def split(k,indices):
    for a,b in StratifiedGroupKFold(k,shuffle=True,random_state=42).split(X.iloc[indices],y[indices],g[indices]):
        a,b=indices[a],indices[b]
        assert not set(g[a]) & set(g[b]) and len(set(y[b]))==3
        yield a,b
dev,test = next(split(5,np.arange(len(y))))
folds=list(split(3,dev))
