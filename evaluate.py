"""Run nested grouped stack experiments, preserving the original holdout."""
import itertools,json,joblib
import numpy as np
import pandas as pd
from scipy.special import softmax
from scipy.stats import binomtest,wilcoxon,spearmanr
from sklearn.ensemble import AdaBoostClassifier,RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score,balanced_accuracy_score,confusion_matrix,
    f1_score,precision_score,recall_score,roc_auc_score,matthews_corrcoef,log_loss)
from imblearn.pipeline import make_pipeline
from imblearn.over_sampling import SMOTE
from sklearn.preprocessing import StandardScaler
from dataset import X,y,g,dev,test,out
from ensemble import Stack,folds,margins,NAMES

def metrics(t,p):
    q=p.argmax(1)
    return dict(accuracy=accuracy_score(t,q),balanced=balanced_accuracy_score(t,q),
        macro=f1_score(t,q,average='macro'),weighted=f1_score(t,q,average='weighted'),
        precision=precision_score(t,q,average='macro',zero_division=0),
        precision_weighted=precision_score(t,q,average='weighted',zero_division=0),
        recall_weighted=recall_score(t,q,average='weighted'),
        recall=recall_score(t,q,average=None).tolist(),matrix=confusion_matrix(t,q).tolist(),
        auc=roc_auc_score(t,p,multi_class='ovr'),mcc=matthews_corrcoef(t,q),
        loss=log_loss(t,p),brier=np.square(p-np.eye(3)[t]).sum(1).mean())

def run(a,b):
    assert not set(g[a]) & set(g[b])
    s=Stack().fit(X.iloc[a],y[a],g[a])
    z=margins(s.models,X.iloc[b])
    p=softmax(z.reshape(-1,3,3),axis=2)
    outputs={k:p[:,i] for i,k in enumerate(NAMES)}
    outputs['Soft vote']=p.mean(1)
    outputs['Weighted vote']=np.average(p,axis=1,weights=[1,1,2])
    outputs['Stack']=s.meta.predict_proba(z)
    for key,m in [('AdaBoost',AdaBoostClassifier(random_state=42)),
        ('RF without SMOTE',RandomForestClassifier(random_state=42)),
        ('RF with SMOTE',make_pipeline(StandardScaler(),SMOTE(random_state=42),RandomForestClassifier(random_state=42)))]:
        outputs[key]=m.fit(X.iloc[a],y[a]).predict_proba(X.iloc[b])
    return s,outputs

history=[]
for seed in [129,317]:
    for i,(a,b) in enumerate(folds(y[dev],g[dev],seed)):
        print('Grouped fold',seed,i,flush=True)
        fit,probs=run(dev[a],dev[b])
        for name,p in probs.items():
            stats=metrics(y[dev[b]],p)
            history.append(dict(seed=seed,fold=i,model=name,C=fit.meta.C,
                pathological=stats['recall'][2],**{k:v for k,v in stats.items() if np.isscalar(v)}))
df=pd.DataFrame(history)
df.to_csv(out/'folds.csv',index=False)
cv=df.groupby('model')[['macro','balanced','accuracy','pathological','auc']].agg(['mean','std'])
cv.columns=['_'.join(c) for c in cv]
cv.to_csv(out/'cv.csv')
print(cv)
s,probs=run(dev,test)
t=y[test]
results={k:metrics(t,p) for k,p in probs.items()}
print('Held out',[(k,v['macro']) for k,v in results.items()])
joblib.dump(s,out/'stack.joblib',compress=3)
X.iloc[dev].to_csv(out/'reference.csv',index=False)
p=probs['Stack']
q=p.argmax(1)
np.testing.assert_allclose(joblib.load(out/'stack.joblib').predict_proba(X.iloc[test]),p)
phi=s.contributions(X.iloc[test])
np.savez_compressed(out/'explanations.npz',phi=phi,x=X.iloc[test].values)
alternative=probs['RF with SMOTE'].argmax(1)
win=int(((q==t)&(alternative!=t)).sum())
lose=int(((q!=t)&(alternative==t)).sum())
groups=[np.where(g[test]==f)[0] for f in np.unique(g[test])]
delta=np.array([int((q[r]==t[r]).sum())-int((alternative[r]==t[r]).sum()) for r in groups])
rng=np.random.default_rng(42)
def macro(a):
    m=np.bincount(3*t[a]+q[a],minlength=9).reshape(3,3)
    n=np.bincount(3*t[a]+alternative[a],minlength=9).reshape(3,3)
    def f(m):
        return (2*m.diagonal()/np.maximum(m.sum(0)+m.sum(1),1)).mean()
    return f(m)-f(n)
samples=[macro(np.concatenate([groups[j] for j in rng.integers(len(groups),size=len(groups))])) for _ in range(2000)]
comparison=dict(win=win,lose=lose,mcnemar=binomtest(win,win+lose).pvalue if win+lose else 1.,
    wilcoxon=wilcoxon(delta).pvalue if delta.any() else 1.,interval=np.quantile(samples,[.025,.975]).tolist())
diversity={a+' / '+b:float((probs[a].argmax(1)!=probs[b].argmax(1)).mean()) for a,b in itertools.combinations(NAMES,2)}
reliability=[]
for j in range(10):
    rows=np.minimum((10*p.max(1)).astype(int),9)==j
    if rows.any():
        reliability.append([int(rows.sum()),float(p[rows].max(1).mean()),float((q[rows]==t[rows]).mean())])
print('Permutation stability',flush=True)
perms=[]
for i in range(21):
    variants=[]
    for _ in range(6):
        temp=X.iloc[test].copy()
        temp.iloc[:,i]=rng.permutation(temp.iloc[:,i].values)
        variants.append(temp)
    values=s.predict_proba(pd.concat(variants)).reshape(6,len(test),3)
    perms.append([results['Stack']['macro']-f1_score(t,v.argmax(1),average='macro') for v in values])
importance=np.abs(phi[:,:,:-1]).mean(0)
stats=dict(results=results,comparison=comparison,diversity=diversity,cv=cv.to_dict('index'),
    C=s.meta.C,search=s.scores,reliability=reliability,importance=importance.tolist(),
    permutation=np.mean(perms,1).tolist(),spread=np.std(perms,1,ddof=1).tolist(),
    rho=float(spearmanr(importance.mean(0),np.mean(perms,1)).statistic))
(out/'validation.json').write_text(json.dumps(stats,indent=2))
pd.DataFrame(dict(source=X.index[test],truth=t,stack=q,forest=alternative,
    normal=p[:,0],suspect=p[:,1],pathological=p[:,2])).to_csv(out/'predictions.csv',index=False)
print(comparison,flush=True)
