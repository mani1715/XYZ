"""Raw-margin stacking with an exactly additive linear SHAP decomposition."""
import numpy as np
import pandas as pd
import xgboost as xgb
from lightgbm import LGBMClassifier
from catboost import CatBoostClassifier, Pool
from scipy.special import softmax
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import f1_score

NAMES = ['XGBoost','LightGBM','CatBoost (fixed)']

def folds(y,g,seed):
    cv=StratifiedGroupKFold(3,shuffle=True,random_state=seed)
    for a,b in cv.split(np.zeros(len(y)),y,g):
        assert not set(g[a]) & set(g[b])
        assert len(set(y[a]))==len(set(y[b]))==3
        yield a,b

def base(X,y):
    models=[
        xgb.XGBClassifier(n_estimators=90,max_depth=4,learning_rate=.09,n_jobs=2,random_state=42),
        LGBMClassifier(n_estimators=80,num_leaves=12,learning_rate=.08,verbosity=-1,n_jobs=2,random_state=42),
        CatBoostClassifier(iterations=110,depth=5,learning_rate=.15,thread_count=2,
                           verbose=False,allow_writing_files=False,random_seed=42)]
    return [m.fit(X,y) for m in models]

def margins(models,X):
    x,l,c=models
    return np.hstack([x.predict(X,output_margin=True),l.predict(X,raw_score=True),
                      c.predict(X,prediction_type='RawFormulaVal',thread_count=2)])

class Stack:
    def fit(self,X,y,g):
        self.features=list(X)
        z=np.zeros((len(y),9))
        splits=list(folds(y,g,73))
        for a,b in splits:
            z[b]=margins(base(X.iloc[a],y[a]),X.iloc[b])
        # Select the meta regularization by grouped validation on development OOF features.
        self.scores={}
        for C in [.01,.1,1]:
            pred=np.zeros_like(y)
            for a,b in splits:
                pred[b]=LogisticRegression(C=C,max_iter=1000).fit(z[a],y[a]).predict(z[b])
            self.scores[C]=float(f1_score(y,pred,average='macro'))
        self.meta=LogisticRegression(C=max(self.scores,key=self.scores.get),max_iter=1000).fit(z,y)
        self.models=base(X,y)
        return self

    def predict_proba(self,X):
        X=pd.DataFrame(np.asarray(X),columns=self.features)
        return self.meta.predict_proba(margins(self.models,X))

    def contributions(self,X):
        X=pd.DataFrame(np.asarray(X),columns=self.features)
        x,l,c=self.models
        raw=np.concatenate([
            x.get_booster().predict(xgb.DMatrix(X,nthread=2),pred_contribs=True),
            l.booster_.predict(X,pred_contrib=True,num_threads=2).reshape(len(X),3,-1),
            c.get_feature_importance(Pool(X),type='ShapValues',thread_count=2)],axis=1)
        phi=np.einsum('kj,njf->nkf',self.meta.coef_,raw)
        phi[:,:,-1]+=self.meta.intercept_
        np.testing.assert_allclose(softmax(phi.sum(2),axis=1),self.predict_proba(X),atol=2e-5)
        return phi
