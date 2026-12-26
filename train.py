from dataset import *
print('Development / test',np.bincount(y[dev]),np.bincount(y[test]),flush=True)
X.iloc[dev].describe().T.to_csv(out/'summary.csv')
for kind in ['pearson','spearman']:
    X.iloc[dev].corr(kind).to_csv(out/(kind+'.csv'))
q1,q3=X.iloc[dev].quantile(.25),X.iloc[dev].quantile(.75)
((X.iloc[dev].sub((q1+q3)/2).abs()>2*(q3-q1)).sum()).to_csv(out/'outliers.csv')
results={}
def score(name,pred):
    t=y[test]
    results[name]=dict(accuracy=accuracy_score(t,pred),balanced=balanced_accuracy_score(t,pred),
        macro=f1_score(t,pred,average='macro'),weighted=f1_score(t,pred,average='weighted'),
        precision=precision_score(t,pred,average='macro',zero_division=0),
        recall=recall_score(t,pred,average=None).tolist(),mcc=matthews_corrcoef(t,pred),
        matrix=confusion_matrix(t,pred).tolist())
models={'Logistic regression':LogisticRegression(max_iter=1500,class_weight='balanced'),
        'KNN':KNeighborsClassifier(), 'SVM':SVC(class_weight='balanced'),
        'Decision tree':DecisionTreeClassifier(random_state=42),'Gaussian NB':GaussianNB(),
        'Random forest':RandomForestClassifier(random_state=42),
        'Extra trees':ExtraTreesClassifier(random_state=42)}
for name,m in models.items():
    pipe=make_pipeline(StandardScaler(),m)
    oof=np.zeros_like(y)
    for a,b in folds:
        oof[b]=pipe.fit(X.iloc[a],y[a]).predict(X.iloc[b])
    score(name,pipe.fit(X.iloc[dev],y[dev]).predict(X.iloc[test]))
    results[name]['cv']=f1_score(y[dev],oof[dev],average='macro')
sm=make_pipeline(StandardScaler(),SMOTE(random_state=42),RandomForestClassifier(random_state=42))
score('Forest + SMOTE',sm.fit(X.iloc[dev],y[dev]).predict(X.iloc[test]))
def fit(rows,params):
    return CatBoostClassifier(**params,verbose=False,thread_count=4,random_seed=42,
        allow_writing_files=False).fit(X.iloc[rows],y[rows])
def objective(trial):
    params=dict(depth=trial.suggest_int('depth',4,6),iterations=trial.suggest_int('iterations',100,240),
        learning_rate=trial.suggest_float('learning_rate',.05,.2),
        auto_class_weights=trial.suggest_categorical('auto_class_weights',['None','SqrtBalanced','Balanced']))
    z=np.zeros((len(y),3))
    for a,b in folds:
        z[b]=fit(a,params).predict(X.iloc[b],prediction_type='RawFormulaVal')
    np.save(out/f'trial{trial.number}.npy',z[dev])
    return f1_score(y[dev],z[dev].argmax(1),average='macro')
study=optuna.create_study(direction='maximize',sampler=optuna.samplers.TPESampler(seed=42,n_startup_trials=4))
study.optimize(objective,n_trials=9)
study.trials_dataframe().to_csv(out/'trials.csv',index=False)
best=study.best_trial
z=np.load(out/f'trial{best.number}.npy')
temp=minimize_scalar(lambda t:log_loss(y[dev],softmax(z/t,axis=1)),bounds=(.2,5),method='bounded').x
model=fit(dev,best.params)
model.save_model(str(out/'model.cbm'))
logits=model.predict(X.iloc[test],prediction_type='RawFormulaVal')
p=softmax(logits/temp,axis=1)
score('CatBoost',p.argmax(1))
results['CatBoost'].update(cv=best.value,auc=roc_auc_score(y[test],p,multi_class='ovr'),
    brier=float(((p-np.eye(3)[y[test]])**2).sum(axis=1).mean()),
    raw_loss=log_loss(y[test],softmax(logits,axis=1)),loss=log_loss(y[test],p))
shap=model.get_feature_importance(Pool(X.iloc[test],y[test]),type='ShapValues')
samples=X.iloc[test].copy()
samples['source']=idx[test]+1
samples['label']=y[test]
samples['prediction']=p.argmax(1)
samples['confidence']=p.max(1)
samples['score']=p@np.array([0,50,100])
samples.to_csv(out/'examples.csv',index=False)
report=dict(results=results,temp=temp,counts=np.bincount(d.NSP.astype(int))[1:].tolist(),
    excluded=int(len(x)-len(X)),groups=len(set(g)),test_groups=len(set(g[test])),
    development=len(dev),test=len(test),importance=np.abs(shap[:,:,:-1]).mean(0).tolist())
(out/'report.json').write_text(json.dumps(report,indent=2))
print(results['CatBoost'])
