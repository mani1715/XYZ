# Development and internal evaluation of CTG classifiers for expert segment labels

**Reporting crosswalk**  This project record follows the [TRIPOD+AI checklist](https://www.tripod-statement.org/wp-content/uploads/2019/12/TRIPODAI_checklist.pdf). It identifies missing evidence explicitly. It is not a certification of compliance.

**Summary**  We investigated whether ensembles could improve three-class classification on the public [UCI CTG dataset](https://doi.org/10.24432/C51S4N). Models learned from 21 summaries of 1,636 segments and were evaluated on 474 segments from disjoint recordings. CatBoost classified 442 correctly but missed 20 of 60 Suspect labels. The stack scored 85.43% macro-F1 and the SMOTE forest scored 89.59%. No external, prospective or patient-level validation was possible. Intended use is teaching and model inspection.

|Item|What is reported and what remains unknown|
|---|---|
|1|Title above identifies development, internal evaluation and the classification target.|
|2|Summary above. The accompanying [study results](MODULES.md) give methods, estimates and limitations.|
|3|The motivating task is to explore imbalance and interpretability for recorded CTG segments. Intended users are students and reviewers using examples. No defined clinical population or socioeconomic comparison is supported.|
|4|Compare individual, voting and stacked classifiers and examine calibration, minority recall and explanations.|
|5|Secondary analysis of the Data and Raw Data sheets in CTG.xls. Acquisition dates and follow-up are unavailable. Repository publication year is not a measurement date.|
|6|Include all 2,126 labeled rows for initial audit. No reliable patient eligibility criteria, recruitment flow, sites or treatment history are available here.|
|7|dataset.py checks alignment and completeness, rounds eight decimals and removes duplicate or conflicting vectors. Sixteen rows leave the grouped analysis. The row-split paper exercise is separate.|
|8|The reference is the obstetricians' consensus NSP code supplied by UCI. It describes the same recording segment. No future endpoint, independent adjudication or assessor blinding can be established.|
|9|All 21 numeric features are listed in [dictionary.csv](artifacts/study/dictionary.csv). Inputs exclude morphology and identifiers. No new measurements were obtained. Instrument and assessor variation cannot be quantified.|
|10|Available sample determined the size. No prospective power calculation was made. The 57 Pathological evaluation segments limit precision.|
|11|No absent predictor values were found. No imputation was performed. Ambiguous duplicate labels were excluded.|
|12|[Protocol](README.md) and [analysis](MODULES.md) specify grouped split, scaling, training, nested vote selection, discrimination, calibration and paired comparisons. Recording bootstrap addresses clustering for the stack–forest difference. Site heterogeneity and net clinical benefit were not assessed.|
|13|Compare four resamplers, inverse-frequency weighting and no resampling. Fold-specific training preserves evaluation frequencies. Report macro-F1 and balanced accuracy alongside calibration.|
|14|No suitable protected-group attributes exist for an equity analysis. Class balance does not establish demographic fairness. Simulated profile fields are excluded.|
|15|Models return probabilities and their argmax. An exploratory index weights labels by 0, 50, 100. Low confidence is below 0.75. Vote thresholds are offline experiments. A separate development-selected binary forest adds a review flag at 13/100 without changing the classifier. See the [audit](artifacts/study/pathology-audit.json).|
|16|Same archive, preprocessing and segment definition in both partitions. [Cohort statistics](artifacts/study/cohorts.csv) compare feature distributions. Group splitting changes class proportions.|
|17|No ethics approval, exemption, consent waiver or authorization for live patient studies is documented. Confirm applicable institutional requirements before enrolling reviewers or collecting data.|
|18|Funding, conflicts, protocol registration and author disclosures need team confirmation. The module plan and local code document the current workflow. UCI data are linked under CC BY 4.0. Code is available in this workspace. No public release or preregistration is claimed.|
|19|No patient or public involvement has been documented.|
|20|2,126 → 2,110 retained → 1,636 development and 474 evaluation. See manifest.json for file and label counts. Patient counts and subgroup characteristics are unknown.|
|21|Development N/S/P counts are 1,288/230/118, evaluation 357/60/57. These counts include segments within shared files. Synthetic rows are never evaluation subjects.|
|22|[Training](train.py), [stacking](ensemble.py), [study](study.py), [inference](app.py) and [manifest](artifacts/study/manifest.json) identify hyperparameters, model files and probability transforms.|
|23|[Results](MODULES.md) report classification and calibration outcomes, repeated-fold variability and an interval for the paired macro-F1 difference. Precision intervals for all estimates, site and subgroup performance remain unreported.|
|24|Temperature scaling changed CatBoost log loss from 0.1686 to 0.1697. The exploratory sigmoid and isotonic voting fits are separate. No model was updated using holdout labels.|
|25|Forest with SMOTE had higher holdout macro-F1 than the stack. The vote's development advantage did not establish holdout superiority.|
|26|One historical archive, limited minority support, related segments, unknown subject identity, shared tuning/calibration predictions and repeated holdout inspection restrict transportability and inference.|
|27|Reject missing or malformed vectors and check histogram consistency. A human must verify units, source and context. Before clinical consideration, obtain oversight, lock a protocol, evaluate independent patient-level data, assess fairness, and examine workflow harms.|

