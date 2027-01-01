# AIML-A02 · Review of the 11 project modules

**Scope**  Fetal Health Risk Assessment learns the expert-assigned UCI CTG segment label from 21 numeric summaries. This is an educational prototype. Use public examples and simulated data only. Clinical use is outside the evidence available here.

## Module audit

|Module|Evidence in this workspace|Checkpoint status|
|---|---|---|
|M0 Foundations|[Worked notebook](Foundations.ipynb), [logistic regression](LogisticRegression.ipynb), [KNN](KNN.ipynb), [SVM](SVM.ipynb), [forest](RandomForest.ipynb), [one-page primer](CTG-primer.pdf)|Executed examples supplied. Each member still needs to do and explain their investigation.|
|M1 EDA|Foundations plots, [dictionary and development statistics](artifacts/study/dictionary.csv), [outliers](artifacts/outliers.csv), [Pearson](artifacts/pearson.csv), [Spearman](artifacts/spearman.csv), [cohort summaries](artifacts/study/cohorts.csv)|Computed. Clinical interpretation requires review.|
|M2 Preprocessing|[Grouped splits](dataset.py), [pipelines](study.py), [fold comparisons and selected features](artifacts/study/preprocessing.csv), [fitted forest pipeline](artifacts/study/training-pipeline.joblib)|Ten training configurations tested in three development folds.|
|M3 Baselines|[Seven classifiers](artifacts/study/baselines.csv), [LightGBM reproduction](artifacts/study/paper.csv)|Completed as a protocol approximation. Original split assignments are unavailable.|
|M4 Ensembles|[Boosters and stacking](ensemble.py), [voting and diversity](evaluate.py), [six-fold comparison](artifacts/study/comparison.csv)|Voting led mean development macro-F1. Superiority over the strongest forest comparator did not hold on the holdout.|
|M5 Optimization|[CatBoost trials](artifacts/trials.csv), [vote trials](artifacts/study/weights-holdout.csv), [threshold grid](artifacts/study/thresholds.csv), saved temperature, sigmoid and isotonic fits|Nested vote evaluation completed. GA and PSO were optional and omitted.|
|M6 Validation|[Matrices and paired tests](artifacts/validation.json), [ablation results](artifacts/study/ablation.csv), [plot](artifacts/study/validation.png)|Internal evaluation completed. No independent cohort.|
|M7 XAI|[SHAP distributions](static/swarm2.png), [local methods](explain.py), [example PDF](artifacts/stack-report.pdf), [review worksheet](artifacts/study/review-cases.csv)|Implementation complete. Guide or clinician sign-off pending.|
|M8 Risk and review|[Review desk and model comparison](src/reviewDesk.tsx), [review logic](rules.py), [configuration](rules.json), doctor POST /predict, PDF|Experimental index, [binary review flag](pathology.py) and [held-out audit](artifacts/study/pathology-audit.json). No authorized treatment protocol.|
|M9 Application|[Role permissions and deployment](README.md), [trends](src/trends.tsx), [reports](report_pdf.py)|Local demo with separate doctor and admin workspaces.|
|M10 Verification and reporting|[Test record](TESTING.md), [version manifest](artifacts/study/manifest.json), [reporting checklist](TRIPOD.md), [usability protocol](REVIEW.md), [scorer](sus.py), [admin scoring page](src/usability.tsx), [project report](Project-Report.pdf)|Engineering checks and reporting tools supplied. Real usability responses and institutional declarations are outstanding.|

## Study design

The [UCI CTG archive](https://doi.org/10.24432/C51S4N) contains 2,126 segments. Normal, Suspect and Pathological counts are 1,655, 295 and 176. The largest class is 9.40 times the smallest. After rounding to eight decimals, identical labeled vectors are collapsed and ambiguous vectors removed. This leaves 2,110 segments in 352 source files. There are no missing predictor cells. Extreme values flagged beyond the usual 1.5 IQR fences remain in the data. No patient ID is available.

The development set has 1,636 segments from 279 files. The remaining 474 segments from 73 files form a previously inspected holdout. All grouped experiments isolate whole recordings. This does not guarantee unique people. The paper exercise below intentionally uses a separate row split and plays no part in model choice.

### M2 · Development screening

Each row changes one setting of a 100-tree forest with standard scaling. Selectors retain 12 predictors. Fold training alone determines scaling, selection, weights and synthetic samples. Values are unweighted three-fold means using seed 42.

|Configuration|Macro-F1 %|Balanced accuracy %|
|---|---:|---:|
|Standard scaling|84.22|82.61|
|Robust scaling|84.04|82.53|
|SMOTE|82.09|84.71|
|Borderline-SMOTE|82.37|85.11|
|ADASYN|82.79|85.78|
|SMOTE-Tomek|81.10|83.84|
|Balanced class weights|82.47|80.05|
|Mutual information|82.74|81.89|
|Recursive elimination|83.21|82.79|
|CatBoost SHAP ranking|83.02|82.09|

The unsampled forest led macro-F1. ADASYN led balanced accuracy. Fold assignments differ from the repeated comparison below. The stored SMOTE pipeline preserves the existing comparator.

### M3 · Reproduction and baseline results

[Nazli et al., Diagnostics 2025](https://www.mdpi.com/2075-4418/15/10/1250) give 90.73% accuracy and 91.34% balanced accuracy in the abstract. Table 4 gives the figures below. The reproduction uses 2,126 rows rounded to three decimals, omits histogram Mean, uses stratified splits with seed 42 and fits SMOTE only on training rows. LightGBM uses library defaults. Differences in rounding, partitions, version, hyperparameters and resampling order can affect results. Related segments may cross this split.

|LightGBM|80/20 accuracy %|80/20 balanced %|Five-fold accuracy %|Five-fold balanced %|
|---|---:|---:|---:|---:|
|Paper, Table 4|95.67|90.93|95.16|91.34|
|Local, original frequencies|95.07|88.83|95.11|90.10|
|Local, SMOTE|94.37|88.53|95.16|91.82|

The next table uses the **recording-grouped holdout**. Macro and weighted precision, recall and F1, OvR AUC, MCC and confusion matrices are recorded in the linked CSV and JSON files. Balanced accuracy equals macro recall. SVM AUC uses decision margins. SVM has no probability-loss estimate.

|Model|Accuracy %|Balanced %|Macro-F1 %|Pathological recall %|
|---|---:|---:|---:|---:|
|Logistic regression|89.24|86.31|83.43|91.23|
|KNN|83.76|63.39|68.70|54.39|
|SVM|89.45|88.31|84.58|94.74|
|Decision tree|90.93|81.39|84.24|84.21|
|Gaussian NB|74.26|83.26|72.01|84.21|
|Random forest|92.41|83.09|86.09|91.23|
|Extra trees|91.35|80.72|83.80|87.72|
|Forest + SMOTE|93.67|88.36|89.59|96.49|
|CatBoost v1|93.25|86.29|88.34|94.74|
|Stack v2|91.98|82.04|85.43|94.74|
|Tuned three-model vote|93.46|85.93|88.69|94.74|

### M4–M6 · Selection, calibration and ablation

In two repetitions of three grouped development folds, the weighted XGBoost, LightGBM and CatBoost vote (weights 1, 1, 2) had macro-F1 82.61% ± 2.07 points, versus 80.54% ± 3.78 points for the scaled forest and 80.31% for forest with SMOTE. The latter led balanced accuracy at 82.42% versus 82.09% for weighted voting. Pairwise disagreement among boosters was only 1.05–3.16% on the holdout. A linear meta-learner combines nine out-of-fold class margins for Stack v2. The stack lost 4.16 macro-F1 points to forest with SMOTE on the holdout. The recording bootstrap percentile interval was −8.97 to −0.43 points. McNemar by segment gave p = 0.115 and Wilcoxon by recording gave p = 0.128 for correctness differences. These exploratory tests use a different statistic from macro-F1. Segment dependence and repeated comparisons limit inference.

A separate experiment combines CatBoost, forest with SMOTE and LightGBM. Each of three outer development folds uses three inner recording folds and 40 seeded Optuna TPE trials on voting weights. Calibration fits one sigmoid or monotonic mapping per class on inner out-of-fold probabilities and normalizes the three outputs. Thresholds range from 0.05 to 0.95 in steps of 0.05. Choose the highest training macro-F1 with Pathological recall at least 0.90, falling back to highest recall if infeasible. Otherwise assign the higher of Normal and Suspect. Weight selection, calibrator fitting and threshold selection share inner predictions. Only outer scores estimate performance of this process. The target is experimental.

|Holdout variant|Macro-F1 %|Balanced %|Pathological recall %|Brier|
|---|---:|---:|---:|---:|
|Tuned vote|88.69|85.93|94.74|0.1037|
|Remove forest resampling, keep weights|87.89|84.45|94.74|0.1057|
|Equal weights|88.53|85.46|94.74|0.1014|
|One tree with SMOTE|72.05|69.56|57.89|0.2996|
|Sigmoid calibration|87.61|84.35|94.74|0.1120|
|Isotonic calibration|88.03|85.74|94.74|0.1085|
|Raw vote with 0.15 cutoff|85.84|85.05|98.25|0.1037|

The 0.15 cutoff increased true Pathological detections from 54 to 56 of 57 and false positives from zero to eight. This illustrates the trade-off. The application keeps its previous decision policy. CatBoost v1 remains the default for class explanations, with its original temperature scaling. Its log loss worsened slightly from 0.1686 to 0.1697. The new vote calibrators also did not improve Brier score. No probability or cutoff is clinically validated.

![Three-fold ablation results and eight-bin holdout reliability](artifacts/study/validation.png)

### M7–M10 · Demonstration and evidence limits

SHAP values add to class margins. Permutation and mean absolute stack SHAP ranks correlate at 0.808. In nine deliberately selected examples, LIME and SHAP shared an average 1.44 of their top three features. The sample is too selective to estimate general stability. CTG-0598 is an instructive error. Both models predicted Suspect for a Pathological reference. CatBoost confidence was 76.1%, just above the 75% flag. Independent review remains important for every prediction.

The [FIGO intrapartum CTG framework](https://doi.org/10.1016/j.ijgo.2015.06.020) considers characteristics of the original trace. Class names in the UCI archive cannot establish FIGO categories from these summaries. The review engine requests a source check and human interpretation, prioritizes the Pathological label for review, and flags low confidence. There is no automatic referral or treatment advice. The dashboard counts saves of simulated assessments across all accounts. See [review protocol](REVIEW.md) for the remaining human work and [Review II](MATH.md) for the equations.


