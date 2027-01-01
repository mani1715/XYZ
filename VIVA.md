# Fetal Health Risk Assessment | Final-year demonstration and viva guide

**AIML-A02** · Explainable ensemble learning for fetal health classification from CTG summaries

## Run the demo

1. Open the project folder in PowerShell. With Docker Desktop running, execute `docker compose up -d --build --wait`. Open `http://127.0.0.1:5080`. Keep the local SQLite volume intact between rehearsals.
2. Use the assigned role accounts. On a new installation, follow the [account setup](README.md) section first. Sign in before screen sharing. The ZIP contains neither live credentials nor the working database.
3. Start with Doctor → Assessments → CTG.xls. The public examples work even when the private workspace is empty. Use the demo cases below with **New assessment → Import CSV**. Each file contains one public UCI record and the 21 input columns only.
4. Keep [CatBoost](artifacts/sample.pdf) and [Stack](artifacts/stack-report.pdf) reports available offline. The [project report](Project-Report.pdf) has a timed walkthrough on page 8.

## Public cases for rehearsal

|Import file|Show the panel|Point to make|
|---|---|---|
|[CTG-0013](demo-inputs/CTG-0013.csv)|Overview|Both models choose Normal. A low index cannot rule out a concern.|
|[CTG-0021](demo-inputs/CTG-0021.csv)|AI explanation → తెలుగు → full breakdown|CatBoost gives an index of 86.0. Prolonged heart rate drops contribute about +38.3 index points. Show the opposing effect as well.|
|[CTG-0598](demo-inputs/CTG-0598.csv)|Compare models|Both predict Suspect. The UCI reference is Pathological. Only Stack falls below the confidence cutoff.|
|[CTG-0698](demo-inputs/CTG-0698.csv)|Compare models|CatBoost predicts Suspect and Stack predicts Normal. Neither matches the Pathological reference.|

Importing a CSV creates a new simulated input. A new assessment has no reference label. Find the original ID with **Search records** and open **Compare models** to demonstrate the dataset mismatch.

### Demonstrate Pathological review

Open **Model results → Overview → Pathological detection**. The main models each caught 54 of 57 Pathological segments. The review flag caught 56 of 57 with 25 false flags. Open **Additional catches** for CTG-0698 and CTG-1728. In **Explanation**, distinguish the secondary score from the three-class prediction. Open **Missed by both** for CTG-0598. These cases use the original dataset labels, which are unavailable when entering new measurements.

### Show a complete workflow

- Choose Stack v2. Create a simulated profile, import CTG-0598 and run the assessment. Save, reopen, export a PDF, then select **Mark reviewed**. In Review desk select **Reviewed**. Reopen the review. Switch models to demonstrate that the status is specific to the version reviewed.
- Sign out and sign in as the admin. Show **Hospital trends** and the aggregate CSV. A later save counts again. An admin does not receive a list of private assessments.
- Open **Usability study**. Download the template and explain the study protocol. Use actual approved anonymous responses only. Leave this page empty if none exist.
- Remove only your own rehearsal records after the demo if appropriate. Deleting a case removes its save history from trends.

## Questions to rehearse

**1. What problem does the system address?**  
It estimates the UCI expert label for a CTG segment using 21 numeric inputs and shows which features influenced the model. It cannot infer a verified outcome from a raw waveform.

**2. Why split by recording?**  
Segments from the same recording can be related. All 279 development files are separate from the 73 evaluation files. Unique patient separation cannot be established from this data.

**3. How did you handle class imbalance?**  
The raw dataset has 1,655 Normal and 176 Pathological segments. We compared training-fold resampling and class weighting. The evaluation distribution was left unchanged. We checked macro-F1, balanced accuracy and each class recall.

**4. How does the stack work?**  
Three base learners each contribute three raw class scores. A logistic model learns from nine out-of-fold scores per training row. The base learners are then fitted on all development rows for inference.

**5. Did the ensemble win?**  
Weighted voting led grouped development macro-F1 at 82.61%. On the inspected holdout, forest with SMOTE achieved 89.59%, CatBoost 88.34% and Stack 85.43%. The experiment does not establish that stacking is superior.

**6. Why use two explanations?**  
Tree-based SHAP explains raw class scores. Grouped permutation SHAP explains points on the nonlinear index. The latter jointly changes histogram width, minimum and maximum. It estimates 19 effects from 21 inputs. Correlation can distribute attribution across several features.

**7. How does the index differ from confidence?**  
Confidence is the largest class probability. The index is 50 times the Suspect probability plus 100 times the Pathological probability. A case can have high confidence and a low index. The cutoffs are experimental.

**8. Why keep the reviewer involved?**  
CTG-0598 is a concrete error despite confidence above the CatBoost flag threshold. Checking an explanation cannot prove the prediction is correct. A review marker only records a workflow step.

**9. Which checks can you reproduce?**  
Run `python -m pytest -q`, `npm run build` and `npm run test:ui` after installing the dependencies listed in the README. See [verification evidence](TESTING.md) and [equations](MATH.md). The release builder verifies checksums and ensures each demo input matches its public source.

**10. What is still outstanding?**  
The [guide review](REVIEW.md), genuine faculty usability responses, independent cohort testing, institutional declarations and any required approval remain open. Never present synthetic test scores as study results.

## Submission checklist

- Add and verify team and guide details in a private submission copy of the report.
- Adapt the engineering report to the department's required thesis format and add only genuine signatures and declarations.
- Each member should rerun and explain their assigned notebook. Rehearse one correct classification and one error.
- Submit only the generated release ZIP, the requested report and approved institutional materials. Keep live databases, passwords and private feedback out of the archive.

